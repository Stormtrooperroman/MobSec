<template>
  <div v-if="show" class="sx-overlay" @mousedown.self="close">
    <div class="sx-modal" role="dialog" aria-modal="true" :aria-label="title">
      <div class="sx-header">
        <div class="sx-title">{{ title }}</div>
        <div v-if="selectedPath" class="sx-header-path" :title="selectedPath">{{ displayPath }}</div>
        <button class="sx-close" type="button" aria-label="Close" @click="close">&times;</button>
      </div>

      <div class="sx-body">
        <!-- Explorer (left) -->
        <aside class="sx-sidebar">
          <div class="sx-sidebar-head">
            <span class="sx-sidebar-title">Explorer</span>
            <button class="sx-icon-btn" type="button" title="Collapse all folders" @click="collapseAll">
              <svg viewBox="0 0 16 16" width="14" height="14" aria-hidden="true">
                <path d="M3 5h10M3 8h10M3 11h6" stroke="currentColor" stroke-width="1.4" fill="none" />
              </svg>
            </button>
          </div>

          <div class="sx-tree" role="tree" @scroll.passive="closeMenu()">
            <div class="sx-tree-inner">
              <template v-for="row in rows" :key="row.key">
                <!-- File / folder -->
                <div
                  v-if="row.kind === 'node'"
                  class="sx-row"
                  :class="{
                    'sx-row--selected': !row.entry.isDir && row.entry.path === selectedPath,
                    'sx-row--menu': isMenuFor(row.entry),
                  }"
                  :style="{ paddingLeft: 8 + row.depth * 12 + 'px' }"
                  role="treeitem"
                  tabindex="0"
                  :aria-expanded="row.entry.isDir ? !!expanded[row.entry.path] : undefined"
                  :title="row.entry.path"
                  @click="onRowClick(row.entry)"
                  @keydown.enter.prevent="onRowClick(row.entry)"
                >
                  <span
                    class="sx-chevron"
                    :class="{
                      'sx-chevron--open': row.entry.isDir && expanded[row.entry.path],
                      'sx-chevron--hidden': !row.entry.isDir,
                    }"
                  >
                    <svg viewBox="0 0 16 16" width="12" height="12" aria-hidden="true">
                      <path d="M6 3.5l4.5 4.5L6 12.5" stroke="currentColor" stroke-width="1.5" fill="none" />
                    </svg>
                  </span>
                  <svg v-if="row.entry.isDir" class="sx-icon sx-icon--dir" viewBox="0 0 16 16" aria-hidden="true">
                    <path d="M1.5 3.5h4.3l1.4 1.5h7.3v7.5a1 1 0 0 1-1 1h-11a1 1 0 0 1-1-1z" fill="currentColor" />
                  </svg>
                  <svg v-else class="sx-icon sx-icon--file" viewBox="0 0 16 16" aria-hidden="true">
                    <path
                      d="M4 1.5h5.5L13 5v9a.5.5 0 0 1-.5.5h-8.5a.5.5 0 0 1-.5-.5v-12a.5.5 0 0 1 .5-.5z"
                      stroke="currentColor"
                      stroke-width="1.1"
                      fill="none"
                    />
                  </svg>
                  <span class="sx-name">{{ row.entry.name }}</span>
                  <button
                    class="sx-more"
                    :class="{ 'sx-more--active': isMenuFor(row.entry) || downloadingPath === row.entry.path }"
                    type="button"
                    aria-haspopup="menu"
                    :aria-expanded="isMenuFor(row.entry)"
                    :aria-label="`Actions for ${row.entry.name}`"
                    title="More actions"
                    @click.stop="toggleMenu(row.entry, $event)"
                    @keydown.enter.stop
                    @keydown.space.stop
                  >
                    <font-awesome-icon
                      :icon="downloadingPath === row.entry.path ? 'fa-solid fa-spinner' : 'fa-solid fa-ellipsis'"
                      :spin="downloadingPath === row.entry.path"
                      aria-hidden="true"
                    />
                  </button>
                </div>

                <!-- Load more -->
                <div
                  v-else-if="row.kind === 'more'"
                  class="sx-row sx-row--action"
                  :style="{ paddingLeft: 8 + row.depth * 12 + 18 + 'px' }"
                  role="button"
                  tabindex="0"
                  @click="loadDir(row.dir, true)"
                  @keydown.enter.prevent="loadDir(row.dir, true)"
                >
                  {{ dirs[row.dir] && dirs[row.dir].loading ? 'Loading…' : 'Load more…' }}
                </div>

                <!-- Status: loading / empty / error -->
                <div
                  v-else
                  class="sx-row sx-row--status"
                  :class="{ 'sx-row--error': row.error }"
                  :style="{ paddingLeft: 8 + row.depth * 12 + 18 + 'px' }"
                >
                  <span>{{ row.text }}</span>
                  <button v-if="row.error" class="sx-link-btn" type="button" @click="loadDir(row.dir)">Retry</button>
                </div>
              </template>
            </div>
          </div>

          <div v-if="treeError" class="sx-tree-error" role="alert">
            <span class="sx-tree-error-text">{{ treeError }}</span>
            <button class="sx-link-btn" type="button" @click="treeError = ''">Dismiss</button>
          </div>
        </aside>

        <!-- Editor (right) -->
        <main class="sx-editor">
          <div v-if="selectedPath" v-show="viewState === 'ready'" class="sx-editor-host">
            <MonacoEditor :value="content" :language="language" :read-only="true" />
          </div>
          <div
            v-if="viewState !== 'ready'"
            class="sx-editor-state"
            :class="{ 'sx-editor-state--error': viewState === 'error' }"
          >
            <span v-if="viewState === 'empty'">Select a file in the explorer to view its code.</span>
            <span v-else-if="viewState === 'loading'">Loading file…</span>
            <div v-else class="sx-state-box">
              <p class="sx-state-text">{{ message }}</p>
              <div v-if="viewState === 'message' && selectedEntry" class="sx-state-actions">
                <button class="sx-btn sx-btn--primary" type="button" :disabled="downloading" @click="downloadFile">
                  {{ downloading ? 'Downloading…' : 'Download' }}
                </button>
                <button
                  v-if="messageKind === 'large'"
                  class="sx-btn"
                  type="button"
                  :disabled="downloading"
                  @click="openFile(selectedEntry, { force: true })"
                >
                  View anyway
                </button>
              </div>
              <p v-if="downloadError" class="sx-state-text sx-state-text--error">{{ downloadError }}</p>
            </div>
          </div>
        </main>
      </div>
    </div>

    <div
      v-if="menu.open"
      class="sx-menu"
      role="menu"
      :style="{ left: menu.x + 'px', top: menu.y + 'px' }"
      @keydown.esc.stop.prevent="closeMenu(true)"
    >
      <button ref="menuItem" class="sx-menu-item" type="button" role="menuitem" @click="downloadEntry(menu.entry)">
        <font-awesome-icon :icon="faDownload" aria-hidden="true" />
        <span>{{ menu.entry && menu.entry.isDir ? 'Download as .tar.gz' : 'Download' }}</span>
      </button>
    </div>
  </div>
</template>

<script>
import api from '@/services/api';
import MonacoEditor from './MonacoEditor.vue';

const PAGE_SIZE = 1000;
const MAX_VIEW_BYTES = 2 * 1024 * 1024;
const MENU_WIDTH = 190;
const MENU_HEIGHT = 36;

const EXTENSION_LANGUAGE_MAP = {
  java: 'java',
  kt: 'kotlin',
  kts: 'kotlin',
  js: 'javascript',
  mjs: 'javascript',
  ts: 'typescript',
  json: 'json',
  xml: 'xml',
  html: 'xml',
  htm: 'xml',
  css: 'css',
  smali: 'plaintext',
  sh: 'shell',
  bash: 'shell',
  yaml: 'yaml',
  yml: 'yaml',
  ini: 'ini',
  properties: 'ini',
  md: 'markdown',
  py: 'python',
  c: 'cpp',
  cpp: 'cpp',
  cc: 'cpp',
  h: 'cpp',
  hpp: 'cpp',
  m: 'objective-c',
  swift: 'swift',
  sql: 'sql',
  txt: 'plaintext',
};

function languageFor(path) {
  const match = String(path || '').match(/\.([^./]+)$/);
  return (match && EXTENSION_LANGUAGE_MAP[match[1].toLowerCase()]) || 'plaintext';
}

function formatBytes(bytes) {
  const units = ['B', 'KB', 'MB', 'GB'];
  let size = Number(bytes) || 0;
  let i = 0;
  while (size >= 1024 && i < units.length - 1) {
    size /= 1024;
    i++;
  }
  return `${size.toFixed(i ? 1 : 0)} ${units[i]}`;
}

function errorMessage(e) {
  const detail = e?.response?.data?.detail;
  if (typeof detail === 'string') return detail;
  return e?.message || 'Request failed';
}

async function downloadErrorMessage(e) {
  const data = e?.response?.data;
  if (data instanceof Blob) {
    try {
      const parsed = JSON.parse(await data.text());
      if (typeof parsed?.detail === 'string') return parsed.detail;
    } catch (_) {}
  }
  return errorMessage(e);
}

function normalizeListing(data, dir) {
  const list = Array.isArray(data) ? data : data?.entries ?? data?.items ?? data?.children ?? data?.files ?? [];
  const total = Number.isFinite(data?.total) ? data.total : null;

  const items = list.map(raw => {
    const name =
      raw.name ??
      String(raw.path || '')
        .split('/')
        .pop();
    const type = String(raw.type ?? raw.kind ?? '').toLowerCase();
    const isDir = raw.is_dir ?? raw.isDir ?? raw.is_directory ?? ['dir', 'directory', 'folder'].includes(type);
    return {
      name,
      path: raw.path ?? (dir ? `${dir}/${name}` : name),
      isDir: Boolean(isDir),
      size: raw.size ?? null,
    };
  });

  return { items, total };
}

export default {
  name: 'SourceExplorerModal',
  components: { MonacoEditor },
  props: {
    show: { type: Boolean, default: false },
    artifactId: { type: String, required: true },
    title: { type: String, default: 'Source code' },
    apiBase: { type: String, default: '/artifacts' },
    rootPath: { type: String, default: '' },
  },
  emits: ['close'],
  data() {
    return {
      dirs: {},
      expanded: {},
      selectedPath: '',
      selectedEntry: null,
      content: '',
      viewState: 'empty',
      message: '',
      messageKind: '',
      downloading: false,
      downloadError: '',
      fileToken: 0,
      menu: { open: false, entry: null, x: 0, y: 0 },
      downloadingPath: '',
      treeError: '',
    };
  },
  computed: {
    language() {
      if (this.content.length > MAX_VIEW_BYTES) return 'plaintext';
      return languageFor(this.selectedPath);
    },
    displayPath() {
      const prefix = this.rootPath ? `${this.rootPath}/` : '';
      return prefix && this.selectedPath.startsWith(prefix)
        ? this.selectedPath.slice(prefix.length)
        : this.selectedPath;
    },
    baseUrl() {
      return `${this.apiBase}/${encodeURIComponent(this.artifactId)}`;
    },
    rows() {
      const out = [];
      const walk = (dir, depth) => {
        const st = this.dirs[dir];
        if (!st) return;

        for (const entry of st.items) {
          out.push({ key: entry.path, kind: 'node', entry, depth });
          if (entry.isDir && this.expanded[entry.path]) walk(entry.path, depth + 1);
        }

        if (st.loading && !st.items.length) {
          out.push({ key: `${dir}\0loading`, kind: 'status', text: 'Loading…', depth, dir });
        } else if (st.error) {
          out.push({ key: `${dir}\0error`, kind: 'status', text: st.error, error: true, depth, dir });
        } else if (st.hasMore) {
          out.push({ key: `${dir}\0more`, kind: 'more', depth, dir });
        } else if (st.loaded && !st.items.length) {
          out.push({ key: `${dir}\0empty`, kind: 'status', text: 'Empty folder', depth, dir });
        }
      };
      walk(this.rootPath, 0);
      return out;
    },
  },
  watch: {
    show: {
      immediate: true,
      handler(visible) {
        if (visible) {
          document.addEventListener('keydown', this.onKeydown);
          document.addEventListener('mousedown', this.onDocMouseDown);
          if (!this.dirs[this.rootPath]) this.loadDir(this.rootPath);
        } else {
          document.removeEventListener('keydown', this.onKeydown);
          document.removeEventListener('mousedown', this.onDocMouseDown);
          this.closeMenu();
        }
      },
    },
    artifactId() {
      this.restart();
    },
    rootPath() {
      this.restart();
    },
  },
  beforeUnmount() {
    document.removeEventListener('keydown', this.onKeydown);
    document.removeEventListener('mousedown', this.onDocMouseDown);
  },
  methods: {
    close() {
      this.$emit('close');
    },
    onKeydown(e) {
      if (e.key !== 'Escape') return;
      if (this.menu.open) {
        this.closeMenu(true);
        return;
      }
      this.close();
    },
    onDocMouseDown(e) {
      if (!this.menu.open) return;
      if (e.target.closest?.('.sx-menu, .sx-more')) return;
      this.closeMenu();
    },
    isMenuFor(entry) {
      return this.menu.open && this.menu.entry?.path === entry.path;
    },
    toggleMenu(entry, event) {
      if (this.isMenuFor(entry)) {
        this.closeMenu();
        return;
      }
      const btn = event.currentTarget;
      const rect = btn.getBoundingClientRect();
      const x = Math.max(8, Math.min(rect.right - MENU_WIDTH, window.innerWidth - MENU_WIDTH - 8));
      const flip = rect.bottom + 2 + MENU_HEIGHT > window.innerHeight;
      const y = flip ? Math.max(8, rect.top - MENU_HEIGHT - 2) : rect.bottom + 2;

      this.menuTrigger = btn;
      this.menu = { open: true, entry, x, y };
      this.$nextTick(() => this.$refs.menuItem?.focus());
    },
    closeMenu(restoreFocus = false) {
      if (!this.menu.open) return;
      this.menu = { open: false, entry: null, x: 0, y: 0 };
      if (restoreFocus && this.menuTrigger) this.menuTrigger.focus();
      this.menuTrigger = null;
    },
    restart() {
      this.reset();
      if (this.show) this.loadDir(this.rootPath);
    },
    reset() {
      this.fileToken++;
      this.closeMenu();
      this.treeError = '';
      this.dirs = {};
      this.expanded = {};
      this.selectedPath = '';
      this.selectedEntry = null;
      this.content = '';
      this.message = '';
      this.messageKind = '';
      this.downloadError = '';
      this.viewState = 'empty';
    },
    collapseAll() {
      this.closeMenu();
      this.expanded = {};
    },
    async loadDir(dir, more = false) {
      if (!this.dirs[dir]) {
        this.dirs[dir] = { items: [], loading: false, error: '', hasMore: false, loaded: false };
      }
      const st = this.dirs[dir];
      if (st.loading) return;

      st.loading = true;
      st.error = '';
      try {
        const { data } = await api.get(`${this.baseUrl}/tree`, {
          params: { path: dir, limit: PAGE_SIZE, offset: more ? st.items.length : 0 },
        });
        const { items, total } = normalizeListing(data, dir);
        st.items = more ? st.items.concat(items) : items;
        st.hasMore = total != null ? st.items.length < total : items.length >= PAGE_SIZE;
        st.loaded = true;
      } catch (e) {
        st.error = errorMessage(e);
      } finally {
        st.loading = false;
      }
    },
    onRowClick(entry) {
      if (entry.isDir) {
        this.toggleDir(entry);
      } else {
        this.openFile(entry);
      }
    },
    toggleDir(entry) {
      if (this.expanded[entry.path]) {
        this.expanded[entry.path] = false;
        return;
      }
      this.expanded[entry.path] = true;
      if (!this.dirs[entry.path]) this.loadDir(entry.path);
    },
    async openFile(entry, { force = false } = {}) {
      if (!force && entry.path === this.selectedPath && this.viewState === 'ready') return;

      const token = ++this.fileToken;
      this.selectedPath = entry.path;
      this.selectedEntry = entry;
      this.messageKind = '';
      this.downloadError = '';

      if (!force && entry.size != null && entry.size > MAX_VIEW_BYTES) {
        this.message = `File is too large to preview (${formatBytes(
          entry.size,
        )}). Opening it in the editor may slow down or freeze your browser.`;
        this.messageKind = 'large';
        this.viewState = 'message';
        return;
      }

      this.viewState = 'loading';
      try {
        const { data, headers } = await api.get(`${this.baseUrl}/file`, {
          params: { path: entry.path },
          responseType: 'text',
          transformResponse: [d => d],
        });
        if (token !== this.fileToken) return;

        const contentType = String(headers?.['content-type'] || '');
        if (!contentType.startsWith('text/') || typeof data !== 'string' || data.includes('\u0000')) {
          this.message = 'Binary file — preview is not available.';
          this.messageKind = 'binary';
          this.viewState = 'message';
          return;
        }
        this.content = data;
        this.viewState = 'ready';
      } catch (e) {
        if (token !== this.fileToken) return;
        this.message = errorMessage(e);
        this.viewState = 'error';
      }
    },
    async saveEntry(entry) {
      const endpoint = entry.isDir ? 'archive' : 'file';
      const { data } = await api.get(`${this.baseUrl}/${endpoint}`, {
        params: { path: entry.path },
        responseType: 'blob',
      });
      const blob = data instanceof Blob ? data : new Blob([data]);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = entry.isDir ? `${entry.name || this.artifactId}.tar.gz` : entry.name || 'file';
      document.body.appendChild(link);
      link.click();
      link.remove();
      setTimeout(() => URL.revokeObjectURL(url), 10000);
    },
    async downloadFile() {
      const entry = this.selectedEntry;
      if (!entry || this.downloading) return;

      this.downloading = true;
      this.downloadError = '';
      try {
        await this.saveEntry(entry);
      } catch (e) {
        this.downloadError = await downloadErrorMessage(e);
      } finally {
        this.downloading = false;
      }
    },
    async downloadEntry(entry) {
      this.closeMenu();
      if (!entry || this.downloadingPath) return;

      this.downloadingPath = entry.path;
      this.treeError = '';
      try {
        await this.saveEntry(entry);
      } catch (e) {
        this.treeError = `Couldn't download "${entry.name}": ${await downloadErrorMessage(e)}`;
      } finally {
        this.downloadingPath = '';
      }
    },
  },
};
</script>

<style scoped>
.sx-overlay {
  position: fixed;
  inset: 0;
  background-color: rgba(0, 0, 0, 0.6);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1050;
}

.sx-modal {
  display: flex;
  flex-direction: column;
  width: 96vw;
  max-width: 1500px;
  height: 90vh;
  background-color: #1e1e1e;
  border-radius: 8px;
  overflow: hidden;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.5);
  font-family: -apple-system, 'Segoe UI', system-ui, sans-serif;
}

.sx-header {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 10px 16px;
  background-color: #252526;
  border-bottom: 1px solid #333;
  color: #e0e0e0;
}

.sx-title {
  font-size: 0.95rem;
  font-weight: 600;
  white-space: nowrap;
}

.sx-header-path {
  flex: 1;
  min-width: 0;
  font-family: Consolas, 'SFMono-Regular', Menlo, monospace;
  font-size: 0.8rem;
  color: #9cdcfe;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  direction: rtl;
  text-align: left;
}

.sx-close {
  margin-left: auto;
  background: none;
  border: none;
  padding: 0 4px;
  color: #ccc;
  font-size: 1.5rem;
  line-height: 1;
  cursor: pointer;
}

.sx-close:hover {
  color: #fff;
}

.sx-body {
  flex: 1;
  min-height: 0;
  display: flex;
}

/* ---------- Explorer ---------- */
.sx-sidebar {
  flex: 0 0 300px;
  min-width: 0;
  display: flex;
  flex-direction: column;
  background-color: #252526;
  border-right: 1px solid #333;
  color: #ccc;
}

.sx-sidebar-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 8px 8px 20px;
  font-size: 0.75rem;
  letter-spacing: 0.04em;
  text-transform: uppercase;
  color: #bbb;
}

.sx-icon-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  padding: 0;
  background: none;
  border: none;
  border-radius: 4px;
  color: #ccc;
  cursor: pointer;
}

.sx-icon-btn:hover {
  background-color: #3a3d41;
}

.sx-tree {
  flex: 1;
  min-height: 0;
  overflow: auto;
}

.sx-tree-inner {
  display: inline-block;
  min-width: 100%;
}

.sx-row {
  display: flex;
  align-items: center;
  height: 22px;
  padding-right: 12px;
  font-size: 13px;
  white-space: nowrap;
  cursor: pointer;
  user-select: none;
  outline: none;
}

.sx-row:hover {
  background-color: #2a2d2e;
}

.sx-row:focus-visible {
  outline: 1px solid #007fd4;
  outline-offset: -1px;
}

.sx-row--selected,
.sx-row--selected:hover {
  background-color: #094771;
  color: #fff;
}

.sx-row--action {
  color: #3794ff;
}

.sx-row--status {
  gap: 8px;
  color: #8a8a8a;
  cursor: default;
}

.sx-row--status:hover {
  background: none;
}

.sx-row--error {
  color: #f48771;
}

.sx-link-btn {
  padding: 0;
  background: none;
  border: none;
  color: #3794ff;
  font-size: 13px;
  cursor: pointer;
}

.sx-link-btn:hover {
  text-decoration: underline;
}

.sx-chevron {
  display: inline-flex;
  flex: 0 0 16px;
  align-items: center;
  justify-content: center;
  color: #c5c5c5;
  transition: transform 0.1s;
}

.sx-chevron--open {
  transform: rotate(90deg);
}

.sx-chevron--hidden {
  visibility: hidden;
}

.sx-icon {
  flex: 0 0 16px;
  width: 16px;
  height: 16px;
  margin-right: 6px;
}

.sx-icon--dir {
  color: #c09553;
}

.sx-icon--file {
  color: #9aa5b1;
}

.sx-name {
  overflow: hidden;
  text-overflow: ellipsis;
}

.sx-row--menu {
  background-color: #2a2d2e;
}

.sx-more {
  position: sticky;
  right: 0;
  display: inline-flex;
  flex: 0 0 20px;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 18px;
  margin-left: auto;
  padding: 0;
  background-color: inherit;
  border: none;
  border-radius: 3px;
  color: inherit;
  font-size: 12px;
  cursor: pointer;
  opacity: 0;
}

.sx-row:hover .sx-more,
.sx-row:focus-within .sx-more,
.sx-row--selected .sx-more,
.sx-more--active {
  opacity: 1;
}

.sx-more:hover,
.sx-more--active {
  background-color: #3a3d41;
}

.sx-more:focus-visible {
  outline: 1px solid #007fd4;
}

@media (hover: none) {
  .sx-more {
    opacity: 1;
  }
}

.sx-menu {
  position: fixed;
  z-index: 1100;
  box-sizing: border-box;
  width: 190px;
  padding: 4px;
  background-color: #252526;
  border: 1px solid #454545;
  border-radius: 5px;
  box-shadow: 0 4px 14px rgba(0, 0, 0, 0.5);
}

.sx-menu-item {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
  height: 28px;
  padding: 0 8px;
  background: none;
  border: none;
  border-radius: 3px;
  color: #ccc;
  font-size: 13px;
  text-align: left;
  cursor: pointer;
}

.sx-menu-item svg {
  width: 14px;
  text-align: center;
}

.sx-menu-item:hover,
.sx-menu-item:focus-visible {
  background-color: #094771;
  color: #fff;
  outline: none;
}

.sx-tree-error {
  display: flex;
  align-items: baseline;
  gap: 8px;
  padding: 6px 12px;
  border-top: 1px solid #333;
  color: #f48771;
  font-size: 12px;
}

.sx-tree-error-text {
  flex: 1;
  min-width: 0;
  overflow-wrap: anywhere;
}

/* ---------- Editor ---------- */
.sx-editor {
  position: relative;
  flex: 1;
  min-width: 0;
  background-color: #1e1e1e;
}

.sx-editor-host {
  position: absolute;
  inset: 0;
}

.sx-editor-state {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  text-align: center;
  color: #9d9d9d;
  font-size: 0.95rem;
}

.sx-editor-state--error {
  color: #f48771;
}

.sx-state-box {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  max-width: 480px;
}

.sx-state-text {
  margin: 0;
}

.sx-state-text--error {
  color: #f48771;
  font-size: 0.85rem;
}

.sx-state-actions {
  display: flex;
  gap: 10px;
}

.sx-btn {
  padding: 6px 16px;
  background-color: #3a3d41;
  border: 1px solid #4a4d51;
  border-radius: 4px;
  color: #e0e0e0;
  font-size: 0.85rem;
  cursor: pointer;
}

.sx-btn:hover:not(:disabled) {
  background-color: #45494e;
}

.sx-btn--primary {
  background-color: #0e639c;
  border-color: #0e639c;
  color: #fff;
}

.sx-btn--primary:hover:not(:disabled) {
  background-color: #1177bb;
}

.sx-btn:disabled {
  opacity: 0.6;
  cursor: default;
}

@media (max-width: 700px) {
  .sx-sidebar {
    flex-basis: 200px;
  }
}
</style>
