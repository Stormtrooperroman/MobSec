<template>
  <div class="report-container">
    <!-- Navigation Sidebar -->
    <div class="report-nav">
      <div class="nav-section">
        <h3>Navigation</h3>
        <ul class="nav-list">
          <li>
            <a href="#file-info" class="nav-link">File Information</a>
          </li>
          <li v-if="hasAnyResults">
            <a href="#scan-overview" class="nav-link">Scan Overview</a>
          </li>
          <li class="nav-divider">Modules</li>
          <li v-for="(moduleData, moduleName) in processedModules" :key="moduleName">
            <a :href="`#module-${moduleName}`" class="nav-link">
              {{ formatModuleName(moduleName) }}
            </a>
          </li>
        </ul>
      </div>
    </div>

    <!-- Main Content -->
    <div class="report-main">
      <h1>App Analysis Report</h1>

      <div v-if="loading" class="loading-container">
        <div class="spinner"></div>
        <p>Loading report data...</p>
      </div>

      <div v-else-if="error" class="error-container">
        <h3>Error Loading Report</h3>
        <p>{{ error }}</p>
        <button @click="fetchReport" class="retry-button">Retry</button>
      </div>

      <div v-else class="report-content">
        <!-- File card: info / identifiers / actions -->
        <div id="file-info" class="file-card">
          <div class="file-card__header">
            <div class="file-identity">
              <AppFileIcon :name="reportData.file_info?.name" :file-type="reportData.file_info?.file_type" fill />
              <div class="app-info">
                <h2>{{ reportData.file_info?.name || 'Unknown App' }}</h2>
                <div class="app-meta">
                  <span class="chip">
                    <span class="chip-label">Type</span
                    >{{ reportData.file_info?.file_type?.toUpperCase() || 'Unknown' }}
                  </span>
                  <span class="chip">
                    <span class="chip-label">Size</span>{{ formatFileSize(reportData.file_info?.size) }}
                  </span>
                  <span class="chip">
                    <span class="chip-label">Uploaded</span>{{ formatDate(reportData.file_info?.upload_time) }}
                  </span>
                </div>
              </div>
            </div>

            <div class="scan-info">
              <div :class="['status-badge', getStatusClass()]">
                {{ reportData.scan_info?.status || 'Unknown' }}
              </div>
              <div v-if="reportData.scan_info?.completed_at" class="scan-time">
                <div><span class="scan-time-label">Duration</span> {{ reportData.scan_info?.duration }}</div>
                <div>
                  <span class="scan-time-label">Completed</span> {{ formatDate(reportData.scan_info?.completed_at) }}
                </div>
              </div>
            </div>
          </div>

          <div v-if="hashRows.length" class="file-card__hashes">
            <div class="hash-head">
              <span class="hash-title">File identifiers</span>
              <button
                v-if="hashRows.length > 1"
                type="button"
                class="link-btn"
                :aria-expanded="showAllHashes"
                @click="showAllHashes = !showAllHashes"
              >
                {{ showAllHashes ? 'Show less' : 'Show all hashes' }}
                <font-awesome-icon
                  :icon="['fa-solid', 'fa-chevron-down', 'chevron', { 'chevron--up': showAllHashes }]"
                  aria-hidden="true"
                />
              </button>
            </div>

            <div class="hash-list">
              <div v-for="h in visibleHashes" :key="h.key" class="hash-row">
                <span class="hash-label">{{ h.label }}</span>
                <code class="hash-value">{{ h.value }}</code>
                <button
                  type="button"
                  :class="['icon-btn', { 'icon-btn--done': copiedHash === h.key }]"
                  :title="copiedHash === h.key ? 'Copied!' : `Copy ${h.label}`"
                  :aria-label="`Copy ${h.label}`"
                  @click="copyHash(h)"
                >
                  <font-awesome-icon
                    :icon="copiedHash === h.key ? 'fa-solid fa-check' : 'fa-regular fa-copy'"
                    aria-hidden="true"
                  />
                </button>
              </div>
            </div>
          </div>

          <div class="file-card__actions">
            <button
              type="button"
              class="btn btn--ghost"
              :disabled="!appFile || downloading.app"
              :title="appFile ? `Download ${appFile.name}` : 'App file is not available'"
              @click="downloadApp"
            >
              <font-awesome-icon
                :icon="downloading.app ? 'fa-solid fa-spinner fa-spin' : 'fa-solid fa-download'"
                aria-hidden="true"
              />
              {{ downloading.app ? 'Downloading…' : 'Download app' }}
            </button>
            <button
              type="button"
              class="btn btn--ghost"
              :disabled="!sourceAvailable || downloading.source"
              :title="
                sourceAvailable
                  ? 'Download the source / decompiled code as .tar.gz'
                  : 'Source / decompiled code is not available'
              "
              @click="downloadSource"
            >
              <font-awesome-icon
                :icon="downloading.source ? 'fa-solid fa-spinner fa-spin' : 'fa-solid fa-file-zipper'"
                aria-hidden="true"
              />
              {{ downloading.source ? 'Downloading…' : 'Download source' }}
            </button>
            <button
              type="button"
              class="btn btn--primary"
              :disabled="!sourceAvailable"
              :title="
                sourceAvailable ? 'Browse the source / decompiled code' : 'Source / decompiled code is not available'
              "
              @click="showSourceViewer = true"
            >
              <font-awesome-icon icon="fa-solid fa-code" aria-hidden="true" />
              View source
            </button>
            <div v-if="actionError" class="action-error">{{ actionError }}</div>
          </div>
        </div>

        <!-- Scan Overview -->
        <div id="scan-overview" class="overview-card" v-if="hasAnyResults">
          <h3>Scan Overview</h3>
          <div class="severity-overview">
            <div
              v-for="(count, severity) in totalSeverityCounts"
              :key="severity"
              :class="['severity-badge', 'severity-' + severity.toLowerCase()]"
            >
              {{ severity }}: {{ count }}
            </div>
          </div>
        </div>

        <!-- All modules results displayed sequentially -->
        <div class="modules-container" v-if="reportData.modules">
          <h3>Scan Results</h3>

          <div v-if="Object.keys(processedModules).length === 0" class="no-results">
            <div class="empty-icon">📊</div>
            <h3>No Results Available</h3>
            <p>None of the scan modules produced any results.</p>
          </div>

          <div
            v-for="(moduleData, moduleName) in processedModules"
            :key="moduleName"
            :id="`module-${moduleName}`"
            class="module-section"
          >
            <component
              v-if="moduleData.customUI"
              :is="moduleData.customUI"
              :module-data="moduleData"
              :module-name="moduleName"
              :file-info="reportData.file_info"
            />
            <GenericModule
              v-else
              :module-data="moduleData"
              :module-name="moduleName"
              :file-info="reportData.file_info"
            />
          </div>
        </div>

        <div class="report-actions">
          <button @click="goBack" class="back-button">Back to Files</button>
          <button @click="fetchReport" class="refresh-button">Refresh Report</button>
        </div>
      </div>
    </div>

    <SourceExplorerModal
      :show="showSourceViewer"
      :artifact-id="fileHash"
      :root-path="sourceDir"
      :title="reportData.file_info?.name || 'Source code'"
      @close="showSourceViewer = false"
    />
  </div>
</template>

<script>
import { defineComponent } from 'vue';
import * as Vue from 'vue';
import { loadModule } from 'vue3-sfc-loader';
import GenericModule from '../components/modules/GenericModule.vue';
import api from '@/services/api';
import SourceExplorerModal from '@/components/common/SourceExplorerModal.vue';
import AppFileIcon from '@/components/common/AppFileIcon.vue';

const ARTIFACTS_BASE = '/artifacts';
const SOURCE_DIR = 'source_code';
const APP_EXTENSIONS = ['apk', 'ipa', 'rpm'];

export default defineComponent({
  name: 'ReportView',
  components: {
    GenericModule,
    SourceExplorerModal,
    AppFileIcon,
  },
  props: {
    fileHash: {
      type: String,
      required: true,
    },
  },
  data() {
    return {
      reportData: {},
      loading: true,
      error: null,
      filters: {},
      processedModules: {},
      appFile: null,
      sourceAvailable: false,
      sourceDir: SOURCE_DIR,
      showSourceViewer: false,
      downloading: { app: false, source: false },
      actionError: '',
      showAllHashes: false,
      copiedHash: null,
      copyTimer: null,
    };
  },
  computed: {
    nonEmptyModules() {
      if (!this.reportData.modules) return {};

      return Object.fromEntries(
        Object.entries(this.reportData.modules).filter(
          ([, moduleData]) =>
            moduleData.results &&
            (this.hasFindings(moduleData) || this.hasSummary(moduleData) || Object.keys(moduleData.results).length > 0),
        ),
      );
    },
    hashRows() {
      const hashes = this.reportData.file_info?.hashes || {};
      return [
        { key: 'sha256', label: 'SHA256' },
        { key: 'sha1', label: 'SHA1' },
        { key: 'md5', label: 'MD5' },
      ]
        .map(h => ({ ...h, value: hashes[h.key] }))
        .filter(h => h.value);
    },
    visibleHashes() {
      return this.showAllHashes ? this.hashRows : this.hashRows.slice(0, 1);
    },
    hasAnyResults() {
      return Object.keys(this.nonEmptyModules).length > 0;
    },
    totalSeverityCounts() {
      const counts = {};

      Object.values(this.nonEmptyModules).forEach(moduleData => {
        if (this.hasSeverityCounts(moduleData)) {
          Object.entries(moduleData.results.summary.severity_counts).forEach(([severity, count]) => {
            counts[severity] = (counts[severity] || 0) + count;
          });
        }
      });

      return counts;
    },
  },
  mounted() {
    this.fetchReport();
  },
  beforeUnmount() {
    clearTimeout(this.copyTimer);
  },
  methods: {
    async loadCustomModuleUIs() {
      if (!this.reportData.modules) return;

      try {
        const uiInfoResponse = await api.get('/modules/module-ui-info');
        const moduleUiInfo = uiInfoResponse.data;

        const modules = Object.entries(this.nonEmptyModules);
        const modulesWithUI = await Promise.all(
          modules.map(async ([name, data]) => {
            const moduleKey = name.replace('_module', '').toLowerCase();

            if (moduleUiInfo[moduleKey]?.has_custom_ui) {
              try {
                const response = await api.get(`/modules/module-ui-component/${moduleKey}`);
                const { component_content, component_name } = response.data;

                const options = {
                  moduleCache: {
                    vue: Vue,
                  },
                  async getFile() {
                    return {
                      getContentData: async () => component_content,
                    };
                  },
                  addStyle(textContent) {
                    const style = document.createElement('style');
                    style.textContent = textContent;
                    document.head.appendChild(style);
                  },
                };

                const customUI = await loadModule(`/${component_name}.vue`, options);
                return [name, { ...data, customUI }];
              } catch (error) {
                console.debug(`Error loading custom UI for module ${name}:`, error);
                return [name, { ...data, customUI: null }];
              }
            }

            return [name, { ...data, customUI: null }];
          }),
        );

        this.processedModules = Object.fromEntries(modulesWithUI);
      } catch (error) {
        console.error('Error loading custom module UIs:', error);
        this.processedModules = this.nonEmptyModules;
      }
    },
    async fetchReport() {
      this.loading = true;
      this.error = null;

      try {
        const response = await api.get(`/apps/report/${this.fileHash}`);
        this.reportData = response.data;
        this.checkAvailability();

        if (this.reportData.modules) {
          Object.keys(this.reportData.modules).forEach(moduleName => {
            this.filters[moduleName] = { severity: '', category: '' };
          });
        }
      } catch (err) {
        console.error('Error fetching report:', err);
        this.error = err.message || 'Failed to load report data';
      } finally {
        this.loading = false;
      }
    },
    async copyHash({ key, value }) {
      if (!value) return;

      let ok = false;
      try {
        if (navigator.clipboard && window.isSecureContext) {
          await navigator.clipboard.writeText(value);
          ok = true;
        }
      } catch (e) {
        console.debug('Clipboard API failed, falling back to execCommand:', e);
      }
      if (!ok) ok = this.legacyCopy(value);
      if (!ok) return;

      this.copiedHash = key;
      clearTimeout(this.copyTimer);
      this.copyTimer = setTimeout(() => {
        this.copiedHash = null;
      }, 1500);
    },
    legacyCopy(text) {
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.setAttribute('readonly', '');
      ta.style.cssText = 'position:fixed;top:0;left:0;opacity:0;';
      document.body.appendChild(ta);
      ta.select();
      let ok = false;
      try {
        ok = document.execCommand('copy');
      } catch (e) {
        ok = false;
      }
      document.body.removeChild(ta);
      return ok;
    },
    getStatusClass() {
      const status = this.reportData.scan_info?.status;
      if (!status) return 'status-unknown';

      switch (status.toLowerCase()) {
        case 'completed':
          return 'status-completed';
        case 'failed':
          return 'status-failed';
        case 'scanning':
          return 'status-scanning';
        case 'pending':
          return 'status-pending';
        default:
          return 'status-unknown';
      }
    },
    formatFileSize(bytes) {
      if (!bytes) return 'Unknown';

      const units = ['B', 'KB', 'MB', 'GB'];
      let size = bytes;
      let unitIndex = 0;

      while (size >= 1024 && unitIndex < units.length - 1) {
        size /= 1024;
        unitIndex++;
      }

      return `${size.toFixed(1)} ${units[unitIndex]}`;
    },
    formatDate(dateString) {
      if (!dateString) return 'N/A';

      try {
        const date = new Date(dateString);
        return date.toLocaleString();
      } catch (e) {
        return dateString;
      }
    },
    formatModuleName(name) {
      return name
        .replace('_module', '')
        .split('_')
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(' ');
    },
    formatKey(key) {
      return key
        .split('_')
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(' ');
    },
    hasSummary(moduleData) {
      return moduleData.results && moduleData.results.summary;
    },
    hasFindings(moduleData) {
      return (
        moduleData.results &&
        moduleData.results.findings &&
        Array.isArray(moduleData.results.findings) &&
        moduleData.results.findings.length > 0
      );
    },
    hasSeverityCounts(moduleData) {
      return this.hasSummary(moduleData) && moduleData.results.summary.severity_counts;
    },
    hasCategoryCounts(moduleData) {
      return this.hasSummary(moduleData) && moduleData.results.summary.category_counts;
    },
    filteredSummaryItems(moduleData) {
      if (!this.hasSummary(moduleData)) return {};

      const exclude = ['severity_counts', 'category_counts'];
      return Object.fromEntries(Object.entries(moduleData.results.summary).filter(([key]) => !exclude.includes(key)));
    },
    getAvailableSeverities(moduleData) {
      if (!this.hasFindings(moduleData)) return [];

      const severities = new Set();
      moduleData.results.findings.forEach(finding => {
        if (finding.severity) {
          severities.add(finding.severity);
        }
      });

      return Array.from(severities);
    },
    getAvailableCategories(moduleData) {
      if (!this.hasFindings(moduleData)) return [];

      const categories = new Set();
      moduleData.results.findings.forEach(finding => {
        if (finding.rule_id) {
          categories.add(finding.rule_id);
        }
        if (finding.metadata && finding.metadata.category) {
          categories.add(finding.metadata.category);
        }
      });

      return Array.from(categories).filter(c => c);
    },
    getFilteredFindings(moduleData, moduleName) {
      if (!this.hasFindings(moduleData)) return [];

      const { severity, category } = this.filters[moduleName] || { severity: '', category: '' };

      return moduleData.results.findings.filter(finding => {
        if (severity && finding.severity !== severity) {
          return false;
        }

        if (category) {
          const ruleCategory = finding.rule_id ? finding.rule_id : null;
          const metadataCategory = finding.metadata ? finding.metadata.category : null;

          if (ruleCategory !== category && metadataCategory !== category) {
            return false;
          }
        }

        return true;
      });
    },
    getShortFilePath(path) {
      if (!path) return 'Unknown';

      const parts = path.split('/');
      if (parts.length <= 2) return path;

      return '.../' + parts.slice(-2).join('/');
    },
    hasMetadata(metadata) {
      return Object.values(metadata).some(value => {
        if (Array.isArray(value)) return value.length > 0;
        return !!value;
      });
    },
    async checkAvailability() {
      try {
        const { data } = await api.get(`${ARTIFACTS_BASE}/${this.fileHash}/tree`, {
          params: { path: '', limit: 5000 },
        });
        const entries = data?.entries || [];

        this.sourceAvailable = entries.some(e => e.type === 'dir' && e.name === SOURCE_DIR);
        this.appFile =
          entries.find(e => {
            if (e.type !== 'file') return false;
            const ext = e.name.includes('.') ? e.name.split('.').pop().toLowerCase() : '';
            return APP_EXTENSIONS.includes(ext);
          }) || null;
      } catch (e) {
        this.sourceAvailable = false;
        this.appFile = null;
      }
    },
    downloadApp() {
      if (!this.appFile) return;
      return this.downloadFile(
        `${ARTIFACTS_BASE}/${this.fileHash}/file`,
        { path: this.appFile.path, download: true },
        this.appFile.name,
        'app',
      );
    },
    downloadSource() {
      return this.downloadFile(
        `${ARTIFACTS_BASE}/${this.fileHash}/archive`,
        { path: SOURCE_DIR },
        `${SOURCE_DIR}.tar.gz`,
        'source',
      );
    },
    async downloadFile(url, params, fallbackName, key) {
      this.actionError = '';
      this.downloading[key] = true;
      try {
        const response = await api.get(url, { params, responseType: 'blob' });
        const disposition = response.headers?.['content-disposition'] || '';
        const match = /filename\*=UTF-8''([^;]+)|filename="?([^";]+)"?/i.exec(disposition);
        const filename = match ? decodeURIComponent(match[1] || match[2]) : fallbackName;

        const href = URL.createObjectURL(response.data);
        const link = document.createElement('a');
        link.href = href;
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        link.remove();
        setTimeout(() => URL.revokeObjectURL(href), 10000);
      } catch (e) {
        if (e.response?.status === 404) {
          this.actionError = 'File not found.';
          this.checkAvailability();
        } else {
          this.actionError = e.message || 'Download failed';
        }
      } finally {
        this.downloading[key] = false;
      }
    },
    goBack() {
      this.$router.push('/apps');
    },
  },
  watch: {
    'reportData.modules': {
      immediate: true,
      handler() {
        this.loadCustomModuleUIs();
      },
    },
  },
});
</script>

<style scoped>
.report-container {
  display: flex;
  gap: 15px;
  max-width: 1400px;
  margin: 0 auto;
  padding: 20px;
}

.report-nav {
  position: sticky;
  top: 20px;
  width: 180px;
  height: fit-content;
  background: white;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  padding: 15px;
}

.nav-section h3 {
  margin: 0 0 12px 0;
  color: #2c3e50;
  font-size: 1rem;
}

.nav-list {
  list-style: none;
  padding: 0;
  margin: 0;
}

.nav-list li {
  margin-bottom: 6px;
}

.nav-divider {
  margin: 12px 0 8px 0;
  padding-top: 12px;
  border-top: 1px solid #eee;
  color: #666;
  font-weight: 600;
  font-size: 0.85rem;
}

.nav-link {
  display: block;
  padding: 6px 10px;
  color: #2c3e50;
  text-decoration: none;
  border-radius: 4px;
  transition: background-color 0.2s;
  font-size: 0.9rem;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.nav-link:hover {
  background-color: #f8f9fa;
  color: #0366d6;
}

.report-main {
  flex: 1;
  min-width: 0;
}

html {
  scroll-behavior: smooth;
}

.module-section {
  scroll-margin-top: 20px;
}

@media (max-width: 1024px) {
  .report-container {
    flex-direction: column;
  }

  .report-nav {
    position: relative;
    width: auto;
    top: 0;
  }

  .nav-list {
    display: flex;
    flex-wrap: wrap;
    gap: 10px;
  }

  .nav-list li {
    margin: 0;
  }

  .nav-divider {
    width: 100%;
    margin: 10px 0;
  }
}

.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px;
}

.spinner {
  border: 4px solid rgba(0, 0, 0, 0.1);
  border-radius: 50%;
  border-top: 4px solid #3498db;
  width: 40px;
  height: 40px;
  animation: spin 1s linear infinite;
  margin-bottom: 20px;
}

@keyframes spin {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(360deg);
  }
}

.error-container {
  padding: 20px;
  background-color: #ffeeee;
  border-radius: 8px;
  text-align: center;
}

.file-card,
.overview-card,
.module-section {
  background-color: white;
  border-radius: 8px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
  padding: 20px;
  margin-bottom: 20px;
}

/* ---- File card (info / identifiers / actions) ---- */
.file-card {
  padding: 0;
  overflow: hidden;
}

.file-card__header,
.file-card__hashes,
.file-card__actions {
  padding: 16px 20px;
}

.file-card__header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 16px;
}

.file-card__hashes {
  border-top: 1px solid #e9ecef;
}

.file-card__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
  border-top: 1px solid #e9ecef;
  background-color: #f8f9fa;
}

.file-identity {
  flex: 2;
  min-width: 250px;
  display: flex;
  align-items: stretch;
  gap: 16px;
}

.app-info {
  flex: 1;
  min-width: 0;
}

.app-info h2 {
  margin: 0;
  word-break: break-word;
}

.app-meta {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 10px;
}

.chip {
  display: inline-flex;
  align-items: baseline;
  gap: 6px;
  padding: 3px 10px;
  border-radius: 12px;
  background-color: #f1f3f5;
  color: #343a40;
  font-size: 0.85rem;
}

.chip-label {
  color: #868e96;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
}

.scan-info {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  min-width: 200px;
}

.status-badge {
  padding: 6px 14px;
  border-radius: 16px;
  text-transform: uppercase;
  font-weight: bold;
  font-size: 13px;
  margin-bottom: 8px;
}

.scan-time {
  text-align: right;
  font-size: 0.85rem;
  color: #495057;
  line-height: 1.5;
}

.scan-time-label {
  color: #868e96;
  font-size: 0.75rem;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  margin-right: 4px;
}

/* ---- Hashes ---- */
.hash-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.hash-title {
  color: #495057;
  font-size: 0.85rem;
  font-weight: 600;
}

.hash-list {
  display: grid;
  gap: 6px;
}

.hash-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 6px 6px 6px 10px;
  border-radius: 6px;
  background-color: #f8f9fa;
}

.hash-label {
  flex: 0 0 60px;
  color: #868e96;
  font-size: 0.75rem;
  font-weight: 600;
  letter-spacing: 0.04em;
}

.hash-value {
  flex: 1;
  min-width: 0;
  font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
  font-size: 0.85rem;
  word-break: break-all;
  user-select: all;
}

.icon-btn {
  flex: 0 0 auto;
  width: 30px;
  height: 30px;
  padding: 0;
  background: transparent;
  color: #868e96;
  transition: color 0.15s, background-color 0.15s;
}

.icon-btn:hover {
  background-color: #e9ecef;
  color: #0366d6;
}

.icon-btn--done,
.icon-btn--done:hover {
  color: #28a745;
}

.link-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 2px 6px;
  background: transparent;
  color: #0366d6;
  font-size: 0.85rem;
}

.link-btn:hover {
  text-decoration: underline;
}

.chevron {
  font-size: 0.7rem;
  transition: transform 0.2s;
}

.chevron--up {
  transform: rotate(180deg);
}

.btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  border: 1px solid transparent;
  font-weight: 600;
  transition: background-color 0.15s, border-color 0.15s;
}

.btn--primary {
  margin-left: auto;
  background-color: #0366d6;
  color: #fff;
}

.btn--primary:hover:not(:disabled) {
  background-color: #0256b3;
}

.btn--ghost {
  background-color: #fff;
  border-color: #0366d6;
  color: #0366d6;
}

.btn--ghost:hover:not(:disabled) {
  background-color: #eef5ff;
}

.btn:disabled {
  background-color: #e9ecef;
  border-color: #e9ecef;
  color: #adb5bd;
  cursor: not-allowed;
}

.btn:focus-visible,
.icon-btn:focus-visible,
.link-btn:focus-visible {
  outline: 2px solid #0366d6;
  outline-offset: 2px;
}

.overview-card {
  padding: 20px;
}

.severity-overview {
  display: flex;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 10px;
}

.modules-container {
  margin-top: 30px;
}

.no-results {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  text-align: center;
  color: #6c757d;
  background-color: #f8f9fa;
  border-radius: 8px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  margin-top: 20px;
}

.empty-icon {
  font-size: 48px;
  margin-bottom: 16px;
}

.module-section {
  margin-top: 30px;
  border-left: 5px solid #3498db;
}

.module-header {
  margin-bottom: 24px;
}

.module-title {
  font-size: 1.5rem;
  color: #212529;
  margin-bottom: 16px;
  font-weight: 600;
}

.section-title {
  font-size: 1.25rem;
  color: #343a40;
  margin-bottom: 12px;
  font-weight: 600;
}

.summary-section {
  background-color: #f8f9fa;
  border-radius: 8px;
  padding: 20px;
  margin-top: 10px;
}

.summary-metrics {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(250px, 1fr));
  gap: 16px;
  margin-top: 16px;
}

.summary-label {
  font-weight: 600;
  margin-bottom: 8px;
  color: #495057;
  font-size: 0.9rem;
}

.summary-value {
  font-size: 1.1rem;
  font-weight: 500;
}

.severity-counts,
.category-counts {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}

.severity-badge,
.category-badge {
  display: inline-block;
  padding: 6px 12px;
  border-radius: 20px;
  font-size: 0.85rem;
  font-weight: 600;
}

.severity-error,
.severity-high {
  background-color: #f8d7da;
  color: #721c24;
}

.severity-warning,
.severity-medium {
  background-color: #fff3cd;
  color: #856404;
}

.severity-info,
.severity-low {
  background-color: #d1ecf1;
  color: #0c5460;
}

.category-badge {
  background-color: #e2e3e5;
  color: #383d41;
}

.findings-section {
  margin-top: 24px;
}

.findings-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.findings-filters {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  margin-bottom: 8px;
}

.filter-group {
  display: flex;
  align-items: center;
  gap: 8px;
}

.filter-group label {
  font-weight: 600;
  color: #495057;
  font-size: 0.9rem;
}

.filter-select {
  padding: 6px 12px;
  border: 1px solid #ced4da;
  border-radius: 4px;
  background-color: white;
  font-size: 0.9rem;
  color: #495057;
}

.findings-list {
  display: grid;
  gap: 16px;
}

.finding-card {
  background-color: white;
  border-radius: 8px;
  padding: 16px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  border-left: 4px solid transparent;
}

.finding-card:nth-child(odd) {
  background-color: #f9f9f9;
}

.finding-header {
  display: flex;
  justify-content: space-between;
  margin-bottom: 12px;
  align-items: center;
}

.finding-severity {
  padding: 4px 12px;
  border-radius: 16px;
  font-size: 0.8rem;
  font-weight: 600;
}

.finding-rule {
  font-size: 0.9rem;
  color: #6c757d;
  font-weight: 500;
}

.finding-message {
  font-size: 1rem;
  margin-bottom: 16px;
  line-height: 1.5;
}

.finding-location {
  background-color: #f8f9fa;
  border-radius: 6px;
  padding: 16px;
  margin-bottom: 16px;
  font-size: 0.9rem;
}

.location-details {
  display: flex;
  flex-wrap: wrap;
  gap: 16px;
  margin-bottom: 8px;
}

.detail-label {
  font-weight: 600;
  color: #495057;
}

.location-code {
  margin-top: 12px;
  background-color: #f1f3f5;
  border-radius: 4px;
  padding: 12px;
  overflow-x: auto;
  max-width: 100%;
}

.location-code pre {
  margin: 0;
  white-space: pre-wrap;
  word-wrap: break-word;
  word-break: break-word;
  font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
  font-size: 0.85rem;
  line-height: 1.6;
  max-width: 100%;
}

.location-code code {
  display: block;
  max-width: 100%;
}

.finding-metadata {
  background-color: #f8f9fa;
  border-radius: 6px;
  padding: 16px;
  font-size: 0.9rem;
}

.metadata-item {
  margin-bottom: 8px;
  line-height: 1.5;
}

.metadata-item:last-child {
  margin-bottom: 0;
}

.metadata-key {
  font-weight: 600;
  color: #495057;
}

.no-findings {
  padding: 32px;
}

.empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  color: #6c757d;
}

.empty-state .empty-icon {
  font-size: 32px;
  margin-bottom: 12px;
}

.raw-results {
  margin-top: 24px;
}

.code-container {
  background-color: #f8f9fa;
  border-radius: 8px;
  padding: 16px;
  overflow-x: auto;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.code-container pre {
  margin: 0;
  font-family: 'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace;
  font-size: 0.85rem;
  line-height: 1.6;
}

.action-error {
  flex-basis: 100%;
  color: #721c24;
  font-size: 0.9rem;
}

.report-actions {
  display: flex;
  gap: 10px;
  margin-top: 20px;
}

button {
  padding: 8px 16px;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.back-button {
  background-color: #6c757d;
  color: white;
}

.refresh-button {
  background-color: #28a745;
  color: white;
}

.status-completed {
  background-color: #d4edda;
  color: #155724;
}

.status-failed {
  background-color: #f8d7da;
  color: #721c24;
}

.status-scanning {
  background-color: #cce5ff;
  color: #004085;
}

.status-pending {
  background-color: #fff3cd;
  color: #856404;
}

.status-unknown {
  background-color: #e2e3e5;
  color: #383d41;
}

/* Responsive styles */
@media (max-width: 768px) {
  .scan-info {
    align-items: flex-start;
  }

  .scan-time {
    text-align: left;
  }

  .file-card__actions .btn {
    flex: 1 1 auto;
    justify-content: center;
  }

  .btn--primary {
    margin-left: 0;
  }

  .findings-header {
    flex-direction: column;
    align-items: flex-start;
  }

  .findings-filters {
    margin-top: 12px;
    width: 100%;
  }

  .filter-group {
    width: 100%;
  }

  .filter-select {
    flex-grow: 1;
  }

  .summary-metrics {
    grid-template-columns: 1fr;
  }
}
</style>
