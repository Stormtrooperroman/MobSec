<template>
  <div class="settings-container">
    <h1>Settings</h1>

    <div class="card">
      <h2>Auto-Run Settings</h2>
      <p>Configure which module or chain will automatically run when specific file types are uploaded.</p>

      <form @submit.prevent="saveSettings" class="settings-form">
        <div v-for="ft in fileTypes" :key="ft.key" class="settings-section">
          <h3>{{ ft.label }} Files</h3>
          <div class="setting-row">
            <div class="setting-type">
              <label v-for="opt in actionTypes" :key="opt.value">
                <input
                  type="radio"
                  :name="`${ft.key}-action-type`"
                  v-model="formData[ft.key].type"
                  :value="opt.value"
                  @change="resetAction(ft.key)"
                />
                {{ opt.label }}
              </label>
            </div>

            <div class="setting-action" v-if="formData[ft.key].type === 'module'">
              <label>Select Module:</label>
              <select v-model="formData[ft.key].action">
                <option :value="null">Select a module</option>
                <option v-for="module in modules" :key="module.id" :value="module.id">
                  {{ module.name }}
                </option>
              </select>
            </div>

            <div class="setting-action" v-if="formData[ft.key].type === 'chain'">
              <label>Select Chain:</label>
              <select v-model="formData[ft.key].action">
                <option :value="null">Select a chain</option>
                <option v-for="chain in chains" :key="chain.id" :value="chain.name">
                  {{ chain.name }}
                </option>
              </select>
            </div>
          </div>
        </div>

        <div class="save-section">
          <button type="submit" class="save-btn" :disabled="saving">
            {{ saving ? 'Saving...' : 'Save Settings' }}
          </button>
          <div class="status-message" v-if="statusMessage">
            <span :class="{ success: !isError, error: isError }">
              {{ statusMessage }}
            </span>
          </div>
        </div>
      </form>
    </div>
  </div>
</template>

<script>
import api from '@/services/api';

const FILE_TYPES = [
  { key: 'apk', label: 'APK' },
  { key: 'ipa', label: 'IPA' },
  { key: 'zip', label: 'ZIP' },
  { key: 'rpm', label: 'RPM' },
];

const ACTION_TYPES = [
  { value: '', label: 'None' },
  { value: 'module', label: 'Module' },
  { value: 'chain', label: 'Chain' },
];

const emptyFormData = () => Object.fromEntries(FILE_TYPES.map(({ key }) => [key, { type: '', action: null }]));

export default {
  name: 'SettingsView',
  data() {
    return {
      fileTypes: FILE_TYPES,
      actionTypes: ACTION_TYPES,
      modules: [],
      chains: [],
      saving: false,
      statusMessage: '',
      isError: false,
      formData: emptyFormData(),
    };
  },
  created() {
    this.fetchModules();
    this.fetchChains();
    this.fetchSettings();
  },
  methods: {
    async fetchModules() {
      try {
        const response = await api.get('/modules/?module_type=static');
        this.modules = response.data;
      } catch (error) {
        this.showError('Error fetching modules');
      }
    },
    async fetchChains() {
      try {
        const response = await api.get('/chains/');
        this.chains = response.data;
      } catch (error) {
        this.showError('Error fetching chains');
      }
    },
    async fetchSettings() {
      try {
        const response = await api.get('/settings/auto-run');
        const formData = emptyFormData();
        for (const { key } of FILE_TYPES) {
          formData[key] = {
            type: response.data[`${key}_action_type`] || '',
            action: response.data[`${key}_action`] || null,
          };
        }
        this.formData = formData;
      } catch (error) {
        this.showError('Error fetching settings');
      }
    },
    validateSettings() {
      return FILE_TYPES.filter(({ key }) => this.formData[key].type && !this.formData[key].action).map(
        ({ label }) => `Please select an ${label} action`,
      );
    },
    prepareSettingsData() {
      const data = {};
      for (const { key } of FILE_TYPES) {
        const { type, action } = this.formData[key];
        const configured = type && action;
        data[`${key}_action`] = configured ? action : null;
        data[`${key}_action_type`] = configured ? type : null;
      }
      return data;
    },
    resetAction(key) {
      this.formData[key].action = null;
    },
    showSuccess(message) {
      this.statusMessage = message;
      this.isError = false;
      setTimeout(() => {
        this.statusMessage = '';
      }, 3000);
    },
    showError(message) {
      this.statusMessage = message;
      this.isError = true;
      setTimeout(() => {
        this.statusMessage = '';
      }, 5000);
    },
    async saveSettings() {
      if (this.saving) return;

      const errors = this.validateSettings();
      if (errors.length > 0) {
        this.showError(errors.join(', '));
        return;
      }

      this.saving = true;
      try {
        const settings = this.prepareSettingsData();
        await api.post('/settings/auto-run', settings);
        this.showSuccess('Settings saved successfully!');
      } catch (error) {
        this.showError('Error saving settings. Please try again.');
      } finally {
        this.saving = false;
      }
    },
  },
};
</script>

<style scoped>
.settings-container {
  padding: 20px;
  margin: 0 auto;
}

.card {
  background: white;
  border-radius: 8px;
  padding: 20px;
  box-shadow: 0 2px 4px rgba(0, 0, 0, 0.1);
}

.settings-section {
  margin-bottom: 24px;
  padding: 16px;
  border: 1px solid #eee;
  border-radius: 4px;
}

.setting-row {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.setting-type {
  display: flex;
  gap: 16px;
}

.setting-action {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

select {
  padding: 8px;
  border-radius: 4px;
  border: 1px solid #ddd;
  width: 100%;
  max-width: 300px;
}

.save-section {
  margin-top: 24px;
  display: flex;
  align-items: center;
  gap: 16px;
}

.save-btn {
  padding: 8px 16px;
  background-color: #4caf50;
  color: white;
  border: none;
  border-radius: 4px;
  cursor: pointer;
}

.save-btn:disabled {
  background-color: #cccccc;
  cursor: not-allowed;
}

.status-message {
  font-weight: 500;
}

.success {
  color: #4caf50;
}

.error {
  color: #f44336;
}
</style>
