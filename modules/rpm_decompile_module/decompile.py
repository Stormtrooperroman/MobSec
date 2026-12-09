import os
import sys
import json
import time
import base64
import shutil
import signal
import asyncio
import logging
import tempfile
from typing import Dict, Any, List, Optional, Tuple

from mobsec_modules_library.static.static_module import StaticModule

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)

ZWORD_BIN = os.getenv("ZWORD_BIN", "zword")
ZWORD_WORKERS = int(os.getenv("ZWORD_WORKERS", "4"))
ELF_TIMEOUT = int(os.getenv("ZWORD_ELF_TIMEOUT", "900"))
MAX_ELF_SIZE = int(os.getenv("ZWORD_MAX_ELF_MB", "128")) * 1024 * 1024
MAX_ELFS = int(os.getenv("ZWORD_MAX_ELFS", "500"))


class RpmDecompileModule(StaticModule):
    def __init__(self):
        super().__init__("rpm_decompile_module")

    async def process(self, task_data: Dict[str, Any]) -> Dict[str, Any]:
        base_path = os.path.join("/shared_data", task_data["folder_path"])
        file_path = os.path.join(base_path, task_data["file_name"])

        if not os.path.exists(file_path):
            return {"status": "error", "error": f"File not found: {file_path}"}

        if task_data.get("file_type") != "rpm":
            return {"status": "error", "error": "RPM module only supports RPM files"}

        logger.info(f"Processing RPM: {file_path}")

        output_dir = os.path.join(base_path, "source_code")
        rootfs = os.path.join(output_dir, "rootfs")
        meta_dir = os.path.join(output_dir, "metadata")
        decompiled_dir = os.path.join(output_dir, "decompiled")

        if os.path.isdir(output_dir):
            logger.info(f"Cleaning output directory: {output_dir}")
            shutil.rmtree(output_dir, ignore_errors=True)
        for d in (rootfs, meta_dir, decompiled_dir):
            os.makedirs(d, exist_ok=True)

        # ---- unpack (rootfs + metadata) ----
        ok, err = await self.extract_rpm(file_path, rootfs)
        if not ok:
            return {"status": "error", "error": f"Failed to extract RPM: {err}"}

        await self.dump_metadata(file_path, meta_dir)

        elfs = await asyncio.to_thread(self.find_elfs, rootfs)
        logger.info(f"Found {len(elfs)} ELF files")

        unpack_report = {
            "elf_count": len(elfs),
            "elf_files": [os.path.relpath(e, rootfs) for e in elfs],
        }
        with open(os.path.join(meta_dir, "unpack_report.json"), "w") as f:
            json.dump(unpack_report, f, indent=2)

        # ---- decompile ----
        selected, skipped = self.select_elfs(rootfs, elfs)

        tmp_dirs: List[str] = []
        try:
            store_dir = tempfile.mkdtemp(prefix="zword_store_")
            export_dir = tempfile.mkdtemp(prefix="zword_export_")
            tmp_dirs += [store_dir, export_dir]

            results: List[Dict[str, Any]] = []
            for idx, elf in enumerate(selected, 1):
                rel = os.path.relpath(elf, rootfs)
                logger.info(f"[{idx}/{len(selected)}] Decompiling {rel}")
                results.append(
                    await self.decompile_elf(
                        elf, rel, idx, store_dir, export_dir, decompiled_dir
                    )
                )

            ok_results = [r for r in results if r["status"] == "success"]
            failed = [r for r in results if r["status"] != "success"]

            report = {
                "elf_count": len(elfs),
                "decompiled": len(ok_results),
                "failed": len(failed),
                "skipped": skipped,
                "function_count": sum(r.get("function_count", 0) for r in ok_results),
                "function_status": self.merge_counts(
                    r.get("function_status", {}) for r in ok_results
                ),
                "files": results,
            }
            with open(os.path.join(decompiled_dir, "decompile_report.json"), "w") as f:
                json.dump(report, f, indent=2)

            if selected and not ok_results:
                return {
                    "status": "error",
                    "error": "Failed to decompile any ELF file",
                    "details": report,
                }

            return {
                "status": "success",
                "message": f"RPM extracted, decompiled {len(ok_results)} of {len(elfs)} ELF files",
                "details": {**report, "unpack": unpack_report},
            }
        finally:
            for d in tmp_dirs:
                shutil.rmtree(d, ignore_errors=True)

    async def extract_rpm(self, rpm_path: str, dest: str) -> Tuple[bool, str]:
        script = (
            'set -o pipefail; rpm2cpio "$1" | '
            'cpio -idm --no-absolute-filenames --quiet -D "$2"'
        )
        rc, _, stderr = await self.run_cmd(["bash", "-c", script, "_", rpm_path, dest])
        if rc != 0:
            return False, stderr.strip() or f"exit code {rc}"
        return True, ""

    async def dump_metadata(self, rpm_path: str, meta_dir: str) -> None:
        queries = {
            "info.txt": ["rpm", "-qp", "--nosignature", "-i", rpm_path],
            "requires.txt": ["rpm", "-qp", "--nosignature", "--requires", rpm_path],
            "provides.txt": ["rpm", "-qp", "--nosignature", "--provides", rpm_path],
            "scripts.txt": ["rpm", "-qp", "--nosignature", "--scripts", rpm_path],
            "files.txt": ["rpm", "-qp", "--nosignature", "-lv", rpm_path],
            "signature.txt": ["rpm", "-Kv", rpm_path],
        }
        for name, cmd in queries.items():
            rc, stdout, stderr = await self.run_cmd(cmd)
            with open(os.path.join(meta_dir, name), "w") as f:
                f.write(stdout if stdout else stderr)

    @staticmethod
    def select_elfs(
        rootfs: str, elfs: List[str]
    ) -> Tuple[List[str], List[Dict[str, str]]]:
        selected, skipped = [], []
        for path in elfs:
            rel = os.path.relpath(path, rootfs)
            try:
                size = os.path.getsize(path)
            except OSError:
                continue
            if size == 0:
                skipped.append({"file": rel, "reason": "empty file"})
            elif size > MAX_ELF_SIZE:
                skipped.append(
                    {"file": rel, "reason": f"larger than {MAX_ELF_SIZE >> 20} MB"}
                )
            elif len(selected) >= MAX_ELFS:
                skipped.append(
                    {"file": rel, "reason": f"limit of {MAX_ELFS} files reached"}
                )
            else:
                selected.append(path)
        return selected, skipped

    async def decompile_elf(
        self,
        elf_path: str,
        rel: str,
        idx: int,
        store_dir: str,
        export_dir: str,
        output_dir: str,
    ) -> Dict[str, Any]:
        started = time.monotonic()
        tsv = os.path.join(export_dir, f"{idx}.tsv")
        cmd = [
            ZWORD_BIN,
            "sweep-export",
            elf_path,
            "--output",
            tsv,
            "--store",
            store_dir,
            "--workers",
            str(ZWORD_WORKERS),
        ]

        error = ""
        summary: Optional[Dict[str, Any]] = None
        for attempt in (1, 2):
            if os.path.exists(tsv):
                os.remove(tsv)
            rc, stdout, stderr = await self.run_cmd(cmd, timeout=ELF_TIMEOUT)
            summary = self.parse_json(stdout)
            if (
                rc == 0
                and summary
                and summary.get("exported") is not None
                and os.path.exists(tsv)
            ):
                error = ""
                break
            error = (stderr.strip() or stdout.strip() or f"exit code {rc}")[-500:]
            logger.warning(f"zword failed for {rel} (attempt {attempt}): {error}")
            if rc == 124:
                break

        if error:
            return {"file": rel, "status": "error", "error": error}

        dest = os.path.join(output_dir, rel + ".c")
        counts = await asyncio.to_thread(self.write_c_file, tsv, dest, rel)
        os.remove(tsv)

        return {
            "file": rel,
            "status": "success",
            "output": os.path.relpath(dest, output_dir),
            "function_count": sum(counts.values()),
            "function_status": counts,
            "zword_summary": summary,
            "seconds": round(time.monotonic() - started, 2),
        }

    @staticmethod
    def write_c_file(tsv_path: str, dest: str, rel: str) -> Dict[str, int]:

        os.makedirs(os.path.dirname(dest), exist_ok=True)
        counts: Dict[str, int] = {}
        with open(tsv_path, "r", encoding="utf-8", errors="replace") as src, open(
            dest, "w", encoding="utf-8"
        ) as out:
            out.write(f"// Pseudocode generated by zword from: {rel}\n")
            for line in src:
                line = line.rstrip("\n")
                if not line:
                    continue
                parts = line.split("\t", 3)
                if len(parts) < 3:
                    continue
                addr, status, b64 = parts[0], parts[1], parts[2]
                counts[status] = counts.get(status, 0) + 1

                code = ""
                if b64:
                    try:
                        code = base64.b64decode(b64).decode("utf-8", errors="replace")
                    except ValueError:
                        code = ""

                out.write(f"\n// ---- {addr} [{status}] ----\n")
                out.write(code if code else "// (no pseudocode)")
                if not code.endswith("\n"):
                    out.write("\n")
        return counts

    @staticmethod
    def parse_json(text: str) -> Optional[Dict[str, Any]]:
        try:
            data = json.loads(text)
            return data if isinstance(data, dict) else None
        except ValueError:
            return None

    @staticmethod
    def merge_counts(items) -> Dict[str, int]:
        total: Dict[str, int] = {}
        for counts in items:
            for k, v in counts.items():
                total[k] = total.get(k, 0) + v
        return total

    @staticmethod
    def find_elfs(root: str):
        elfs = []
        for dirpath, _, files in os.walk(root):
            for name in files:
                path = os.path.join(dirpath, name)
                if os.path.islink(path) or not os.path.isfile(path):
                    continue
                try:
                    with open(path, "rb") as f:
                        if f.read(4) == b"\x7fELF":
                            elfs.append(path)
                except OSError:
                    continue
        return sorted(elfs)

    async def run_cmd(self, cmd, timeout: Optional[int] = None):
        process = None
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                start_new_session=True,
            )
            stdout, stderr = await asyncio.wait_for(
                process.communicate(), timeout=timeout
            )
            return (
                process.returncode,
                stdout.decode(errors="replace"),
                stderr.decode(errors="replace"),
            )
        except asyncio.TimeoutError:
            logger.error(f"Timeout ({timeout}s) running {cmd[0]}")
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                pass
            await process.wait()
            return 124, "", f"timeout after {timeout}s"
        except Exception as e:
            logger.error(f"Error running {cmd}: {e}")
            return 1, "", str(e)


if __name__ == "__main__":
    logger.info("Starting RPM decompile module script")
    module = RpmDecompileModule()
    asyncio.run(module.start())
