import os
import sys
import json
import shutil
import asyncio
import logging
from typing import Dict, Any, Tuple

from mobsec_modules_library.static.static_module import StaticModule

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)],
)
logger = logging.getLogger(__name__)


class RpmModule(StaticModule):
    def __init__(self):
        super().__init__("rpm_unpack_module")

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

        if os.path.isdir(output_dir):
            logger.info(f"Cleaning output directory: {output_dir}")
            shutil.rmtree(output_dir, ignore_errors=True)
        for d in (rootfs, meta_dir):
            os.makedirs(d, exist_ok=True)

        ok, err = await self.extract_rpm(file_path, rootfs)
        if not ok:
            return {"status": "error", "error": f"Failed to extract RPM: {err}"}

        await self.dump_metadata(file_path, meta_dir)

        elfs = self.find_elfs(rootfs)
        logger.info(f"Found {len(elfs)} ELF files")

        report = {
            "elf_count": len(elfs),
            "elf_files": [os.path.relpath(e, rootfs) for e in elfs],
        }
        with open(os.path.join(meta_dir, "unpack_report.json"), "w") as f:
            json.dump(report, f, indent=2)

        return {
            "status": "success",
            "message": "RPM extracted",
            "details": report,
        }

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

    async def run_cmd(self, cmd):
        try:
            process = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            stdout, stderr = await process.communicate()
            return (
                process.returncode,
                stdout.decode(errors="replace"),
                stderr.decode(errors="replace"),
            )
        except Exception as e:
            logger.error(f"Error running {cmd}: {e}")
            return 1, "", str(e)


if __name__ == "__main__":
    logger.info("Starting RPM module script")
    module = RpmModule()
    asyncio.run(module.start())
