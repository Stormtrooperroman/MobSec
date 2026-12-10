<template>
  <div class="modules-container page-card">
    <div class="header page-header">
      <h2 class="page-title-main">Available Modules</h2>
    </div>

    <div v-if="externalModules.length > 0" class="modules-section">
      <h3 class="section-title">External Modules</h3>
      <div v-for="group in externalModulesByType" :key="'ext-' + group.type" class="module-type-group">
        <h4 class="module-type-title">{{ formatType(group.type) }}</h4>
        <div class="modules-grid">
          <div v-for="module in group.modules" :key="module.id" class="module-card external-module-card">
            <div class="module-content">
              <div class="module-header">
                <h3>
                  {{ module.name }}
                  <span class="external-badge">External</span>
                </h3>
                <div class="status-container">
                  <span :class="['status-badge', badgeClass(module)]">
                    <font-awesome-icon :icon="badgeIcon(module)" :spin="module.status === 'building'" />
                    {{ badgeLabel(module) }}
                  </span>
                  <pre v-if="module.status === 'error' && module.error_message" class="module-error">{{
                    module.error_message
                  }}</pre>
                </div>
              </div>
              <p class="module-description">{{ module.description }}</p>
              <div class="module-details">
                <div class="detail-item">
                  <span class="detail-label">ID:</span>
                  <span class="detail-value">{{ module.id }}</span>
                </div>
                <div class="detail-item">
                  <span class="detail-label">Version:</span>
                  <span class="detail-value">{{ module.version || 'N/A' }}</span>
                </div>
                <div class="detail-item">
                  <span class="detail-label">Formats:</span>
                  <span class="detail-value">{{ module.input_formats ? module.input_formats.join(', ') : 'All' }}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="modules-section">
      <h3 v-if="internalModules.length > 0" class="section-title">Internal Modules</h3>
      <div v-for="group in internalModulesByType" :key="'int-' + group.type" class="module-type-group">
        <h4 class="module-type-title">{{ formatType(group.type) }}</h4>
        <div class="modules-grid">
          <div v-for="module in group.modules" :key="module.id" class="module-card">
            <div class="module-content">
              <div class="module-header">
                <h3>{{ module.name }}</h3>
                <div class="status-container">
                  <span :class="['status-badge', badgeClass(module)]">
                    <font-awesome-icon :icon="badgeIcon(module)" :spin="module.status === 'building'" />
                    {{ badgeLabel(module) }}
                  </span>
                </div>
              </div>
              <p class="module-description">{{ module.description }}</p>
              <pre v-if="module.status === 'error' && module.error_message" class="module-error">{{
                module.error_message
              }}</pre>
              <div class="module-details">
                <div class="detail-item">
                  <span class="detail-label">ID:</span>
                  <span class="detail-value">{{ module.id }}</span>
                </div>
                <div class="detail-item">
                  <span class="detail-label">Version:</span>
                  <span class="detail-value">{{ module.version || 'N/A' }}</span>
                </div>
                <div class="detail-item">
                  <span class="detail-label">Formats:</span>
                  <span class="detail-value">{{ module.input_formats ? module.input_formats.join(', ') : 'All' }}</span>
                </div>
              </div>
            </div>
            <div class="button-container">
              <button
                class="action-button"
                :class="module.active ? 'warning' : 'success'"
                @click="toggleModule(module)"
                :disabled="module.isLoading || module.status === 'building'"
              >
                <font-awesome-icon
                  :icon="module.isLoading ? 'spinner' : module.active ? 'stop' : 'play'"
                  :spin="module.isLoading"
                />
                {{ module.active ? 'Deactivate' : 'Activate' }}
              </button>
              <button
                class="action-button rebuild"
                @click="rebuildModule(module)"
                :disabled="module.isRebuilding || module.status === 'building'"
              >
                <font-awesome-icon icon="sync" :spin="module.isRebuilding" />
                Rebuild
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div class="modules-section">
      <h3 class="section-title">Emulators</h3>
      <div class="modules-grid">
        <div v-for="emulator in emulators" :key="emulator.name" class="module-card emulator-card">
          <div class="module-content">
            <div class="module-header">
              <h3>{{ emulator.name }}</h3>
              <div class="status-container">
                <span :class="['status-badge', emulator.status === 'running' ? 'active' : 'inactive']">
                  <font-awesome-icon :icon="emulator.status === 'running' ? 'check-circle' : 'times-circle'" />
                  {{ emulator.status === 'running' ? 'Running' : 'Stopped' }}
                </span>
              </div>
            </div>
            <div class="module-details">
              <div class="detail-item">
                <span class="detail-label">Name:</span>
                <span class="detail-value">{{ emulator.name }}</span>
              </div>
              <div class="detail-item" v-if="emulator.config && emulator.config.description">
                <span class="detail-label">Description:</span>
                <span class="detail-value">{{ emulator.config.description }}</span>
              </div>
              <div class="detail-item" v-if="emulator.ports && Object.keys(emulator.ports).length > 0">
                <span class="detail-label">Ports:</span>
                <span class="detail-value">
                  <span v-for="(port, protocol) in emulator.ports" :key="protocol" class="port-badge">
                    {{ protocol }}: {{ port }}
                  </span>
                </span>
              </div>
              <div class="detail-item" v-if="emulator.mapped_ports && Object.keys(emulator.mapped_ports).length > 0">
                <span class="detail-label">Mapped Ports:</span>
                <span class="detail-value">
                  <div
                    v-for="(mapped_port, port_name) in emulator.mapped_ports"
                    :key="port_name"
                    class="mapped-port-item"
                  >
                    <span class="port-name">{{ port_name }}</span>
                    <span class="port-arrow">→</span>
                    <span class="port-value">{{ mapped_port }}</span>
                  </div>
                </span>
              </div>
              <div class="detail-item" v-if="emulator.container_id">
                <span class="detail-label">Container:</span>
                <span class="detail-value">{{ emulator.container_id.substring(0, 12) }}</span>
              </div>
              <div class="detail-item" v-if="emulator.status === 'running'">
                <span class="detail-label">Status:</span>
                <span class="detail-value">{{ emulator.status }}</span>
              </div>
            </div>
          </div>
          <div class="button-container">
            <button
              class="action-button"
              :class="emulator.status === 'running' ? 'warning' : 'success'"
              @click="toggleEmulator(emulator)"
              :disabled="emulator.isLoading || emulator.isClearing"
            >
              <font-awesome-icon
                :icon="emulator.isLoading ? 'spinner' : emulator.status === 'running' ? 'stop' : 'play'"
                :spin="emulator.isLoading"
              />
              {{ emulator.status === 'running' ? 'Stop' : 'Start' }}
            </button>
            <span
              class="tooltip-wrapper"
              :data-tooltip="
                emulator.status === 'running' ? 'Please stop the emulator first to clear its volume' : null
              "
            >
              <button
                class="action-button clear-volume"
                @click="clearEmulatorVolume(emulator)"
                :disabled="emulator.status === 'running' || emulator.isLoading || emulator.isClearing"
              >
                <font-awesome-icon :icon="emulator.isClearing ? 'spinner' : 'trash'" :spin="emulator.isClearing" />
                Clear Volume
              </button>
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import '@/assets/app.css';
import api from '@/services/api';

export default {
  name: 'ModulesView',
  data() {
    return {
      allModules: [],
      emulators: [],
      pollTimer: null,
    };
  },
  computed: {
    internalModules() {
      return this.allModules.filter(module => module.is_external == false);
    },
    externalModules() {
      return this.allModules.filter(module => module.is_external == true);
    },
    internalModulesByType() {
      return this.groupByType(this.internalModules);
    },
    externalModulesByType() {
      return this.groupByType(this.externalModules);
    },
    hasBuilding() {
      return this.allModules.some(m => m.status === 'building');
    },
    shouldPoll() {
      return this.hasBuilding || this.allModules.some(m => m.isLoading || m.isRebuilding);
    },
  },
  watch: {
    shouldPoll(value) {
      if (value) this.startPolling();
      else this.stopPolling();
    },
  },
  beforeUnmount() {
    this.stopPolling();
  },
  methods: {
    badgeClass(m) {
      if (m.status === 'building') return 'building';
      if (m.status === 'error') return 'error';
      return m.active ? 'active' : 'inactive';
    },
    badgeIcon(m) {
      if (m.status === 'building') return 'spinner';
      if (m.status === 'error') return 'exclamation-triangle';
      return m.active ? 'check-circle' : 'times-circle';
    },
    badgeLabel(m) {
      if (m.status === 'building') return 'Building';
      if (m.status === 'error') return 'Error';
      return m.active ? 'Active' : 'Inactive';
    },
    startPolling() {
      if (!this.pollTimer) {
        this.pollTimer = setInterval(this.fetchModules, 2000);
      }
    },
    stopPolling() {
      if (this.pollTimer) {
        clearInterval(this.pollTimer);
        this.pollTimer = null;
      }
    },
    mergeModules(fresh) {
      const byId = new Map(this.allModules.map(m => [m.id, m]));
      this.allModules = fresh.map(f => {
        const current = byId.get(f.id);
        if (!current) return { ...f, isLoading: false, isRebuilding: false };
        Object.assign(current, f);
        return current;
      });
    },
    groupByType(list) {
      const groups = {};
      for (const module of list) {
        const type = module.module_type || 'static';
        if (!groups[type]) {
          groups[type] = [];
        }
        groups[type].push(module);
      }
      return Object.keys(groups)
        .sort()
        .map(type => ({ type, modules: groups[type] }));
    },
    formatType(type) {
      if (!type) return 'Static';
      return type
        .toString()
        .split(/[_-]/)
        .map(word => word.charAt(0).toUpperCase() + word.slice(1))
        .join(' ');
    },
    async fetchModules() {
      try {
        const response = await api.get('/modules/');
        this.mergeModules(response.data);
      } catch (error) {
        console.error('Error fetching modules:', error);
      }
    },
    async toggleModule(module) {
      if (module.isLoading) return;

      module.isLoading = true;
      try {
        await api.post(`/modules/${module.id}/toggle`);
      } catch (error) {
        console.error('Error toggling module:', error);
      } finally {
        await this.fetchModules();
        module.isLoading = false;
      }
    },
    async rebuildModule(module) {
      if (module.isRebuilding) return;

      module.isRebuilding = true;
      try {
        await api.post(`/modules/${module.id}/rebuild`);
      } catch (error) {
        console.error('Error rebuilding module:', error);
      } finally {
        await this.fetchModules();
        module.isRebuilding = false;
      }
    },
    async fetchEmulators() {
      try {
        const response = await api.get('/emulators/list');
        this.emulators = response.data.emulators.map(emulator => ({
          ...emulator,
          isLoading: false,
          isClearing: false,
        }));
      } catch (error) {
        console.error('Error fetching emulators:', error);
      }
    },
    async toggleEmulator(emulator) {
      if (emulator.isLoading) return;

      emulator.isLoading = true;
      try {
        const endpoint = emulator.status === 'running' ? '/emulators/stop' : '/emulators/start';
        const response = await api.post(`${endpoint}?name=${encodeURIComponent(emulator.name)}`);

        if (response.status === 200) {
          await this.fetchEmulators();
        } else {
          console.error('Error toggling emulator:', response.data);
        }
      } catch (error) {
        console.error('Error toggling emulator:', error);
      } finally {
        emulator.isLoading = false;
      }
    },
    async clearEmulatorVolume(emulator) {
      if (emulator.isClearing || emulator.status === 'running') return;

      const confirmed = window.confirm(`Clear all volume data of "${emulator.name}"? This action cannot be undone.`);
      if (!confirmed) return;

      emulator.isClearing = true;
      try {
        await api.post(`/emulators/clear-volume?name=${encodeURIComponent(emulator.name)}`);
        await this.fetchEmulators();
      } catch (error) {
        console.error('Error clearing emulator volume:', error);
      } finally {
        emulator.isClearing = false;
      }
    },
  },
  mounted() {
    this.fetchModules();
    this.fetchEmulators();
  },
};
</script>

<style>
.modules-grid {
  display: grid;
  gap: 24px;
  grid-template-columns: repeat(auto-fill, minmax(320px, 1fr));
  align-items: start;
}

.module-card {
  background-color: white;
  border: 1px solid #e5e7eb;
  border-radius: 12px;
  padding: 24px;
  transition: all 0.2s ease;
  border-left: 4px solid #2563eb;
  background-color: #eff6ff;
  display: flex;
  flex-direction: column;
  min-height: 350px;
}

.module-content {
  flex: 1 0 auto;
}

.module-card:hover {
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
  transform: translateY(-2px);
}

.module-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
}

.module-header h3 {
  font-size: 18px;
  font-weight: 600;
  color: #1f2937;
  margin: 0;
}

.module-description {
  color: #6b7280;
  margin: 12px 0 20px 0;
  line-height: 1.6;
  font-size: 15px;
}

.status-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  border-radius: 9999px;
  font-size: 13px;
  font-weight: 500;
  transition: all 0.2s ease;
}

.status-badge.active {
  background-color: #dcfce7;
  color: #166534;
}

.status-badge.inactive {
  background-color: #f3f4f6;
  color: #374151;
}

.status-badge.building {
  background-color: #dbeafe;
  color: #1e40af;
}

.status-badge.error {
  background-color: #fee2e2;
  color: #991b1b;
}

.module-error {
  margin: 8px 0 0;
  padding: 8px 10px;
  max-height: 120px;
  overflow: auto;
  white-space: pre-wrap;
  word-break: break-word;
  font-size: 12px;
  background-color: #fef2f2;
  color: #991b1b;
  border-radius: 6px;
}

.button-container {
  display: flex;
  gap: 12px;
  margin-top: auto;
  padding-top: 20px;
  border-top: 1px solid #e5e7eb;
}

.action-button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 8px 16px;
  border-radius: 6px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s ease;
  border: 1px solid transparent;
  min-width: 120px;
}

.action-button.success {
  background-color: #ecfdf5;
  color: #059669;
  border-color: #a7f3d0;
}

.action-button.success:hover {
  background-color: #d1fae5;
}

.action-button.warning {
  background-color: #fef2f2;
  color: #dc2626;
  border-color: #fecaca;
}

.action-button.warning:hover {
  background-color: #fee2e2;
}

.action-button:disabled {
  opacity: 0.7;
  cursor: not-allowed;
}

.action-button:disabled:hover {
  background-color: inherit;
  transform: none;
}

.action-button.rebuild {
  background-color: #475569;
  color: white;
  border-color: #334155;
}

.action-button.rebuild:hover {
  background-color: #334155;
}

.action-button.clear-volume {
  background-color: #fff;
  color: #b91c1c;
  border-color: #fca5a5;
}

.action-button.clear-volume:hover:not(:disabled) {
  background-color: #fee2e2;
}

.tooltip-wrapper {
  position: relative;
  display: inline-flex;
}

.tooltip-wrapper > .action-button:disabled {
  pointer-events: none;
}

.tooltip-wrapper[data-tooltip]:hover::after {
  content: attr(data-tooltip);
  position: absolute;
  bottom: calc(100% + 8px);
  right: 0;
  width: max-content;
  max-width: 240px;
  padding: 6px 10px;
  background-color: #1f2937;
  color: #fff;
  font-size: 12px;
  line-height: 1.4;
  border-radius: 6px;
  box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.2);
  z-index: 10;
  pointer-events: none;
}

.tooltip-wrapper[data-tooltip]:hover::before {
  content: '';
  position: absolute;
  bottom: calc(100% - 4px);
  right: 16px;
  border: 6px solid transparent;
  border-top-color: #1f2937;
  z-index: 10;
  pointer-events: none;
}

/* Styles for external modules */
.modules-section {
  margin-bottom: 40px;
}

.section-title {
  font-size: 20px;
  font-weight: 600;
  color: #374151;
  margin-bottom: 20px;
  padding-bottom: 10px;
  border-bottom: 1px solid #e5e7eb;
}

.external-module-card {
  border-left: 4px solid #7c3aed;
  background-color: #f5f3ff;
}

.module-type-group {
  margin-bottom: 28px;
}

.module-type-group:last-child {
  margin-bottom: 0;
}

.module-type-title {
  font-size: 15px;
  font-weight: 600;
  color: #6b7280;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  margin: 0 0 12px 0;
}

.external-badge {
  display: inline-block;
  margin-left: 8px;
  padding: 2px 8px;
  font-size: 12px;
  font-weight: 500;
  background-color: #7c3aed;
  color: white;
  border-radius: 9999px;
  vertical-align: middle;
}

.module-details {
  margin: 16px 0;
  font-size: 14px;
}

.detail-item {
  display: flex;
  margin-bottom: 6px;
}

.detail-label {
  font-weight: 500;
  color: #4b5563;
  width: 100px;
}

.detail-value {
  color: #1f2937;
}

/* Emulator specific styles */
.emulator-card {
  border-left: 4px solid #f59e0b;
  background-color: #fffbeb;
}

.port-badge {
  display: inline-block;
  margin-right: 8px;
  padding: 2px 8px;
  font-size: 12px;
  background-color: #dbeafe;
  color: #1d4ed8;
  border-radius: 4px;
  font-weight: 500;
}

.mapped-port-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 8px;
  margin-bottom: 4px;
  background-color: #f0f9ff;
  border-radius: 4px;
  font-size: 12px;
  font-family: 'Courier New', monospace;
  border-left: 2px solid #3b82f6;
}

.mapped-port-item .port-name {
  font-weight: 600;
  color: #1e40af;
}

.mapped-port-item .port-arrow {
  color: #6b7280;
  font-weight: 500;
}

.mapped-port-item .port-value {
  font-weight: 600;
  color: #dc2626;
}
</style>
