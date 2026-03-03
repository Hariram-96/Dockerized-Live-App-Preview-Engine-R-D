/**
 * Preview SDK - Real-time control of preview screen
 * Allows external control of styles, themes, and content
 */

class PreviewSDK {
  constructor() {
    this.connected = false;
    this.listeners = new Map();
    this.currentTheme = {};
    this.eventSource = null;

    this.init();
  }

  init() {
    // Connect to sync agent for commands
    this.connect();

    // Expose global API
    window.__PREVIEW_SDK__ = this;

    console.log('[PreviewSDK] Initialized');
  }

  connect() {
    // Use polling for simplicity (can upgrade to WebSocket later)
    this.pollForUpdates();
  }

  pollForUpdates() {
    setInterval(async () => {
      try {
        const response = await fetch('/___sync/commands');
        if (response.ok) {
          const commands = await response.json();
          if (commands.length > 0) {
            commands.forEach(cmd => this.executeCommand(cmd));
          }
        }
      } catch (e) {
        // Ignore errors silently
      }
    }, 1000); // Poll every second
  }

  executeCommand(command) {
    const { type, payload } = command;

    switch (type) {
      case 'setColor':
        this.setColor(payload.selector, payload.property, payload.value);
        break;
      case 'setCSS':
        this.setCSS(payload.css);
        break;
      case 'setCSSVariable':
        this.setCSSVariable(payload.name, payload.value);
        break;
      case 'setTheme':
        this.setTheme(payload.theme);
        break;
      case 'injectCSS':
        this.injectCSS(payload.css);
        break;
      case 'executeJS':
        this.executeJS(payload.code);
        break;
      case 'reload':
        window.location.reload();
        break;
      default:
        console.warn('[PreviewSDK] Unknown command:', type);
    }

    // Emit event
    this.emit('command', command);
  }

  // Set color for specific selector
  setColor(selector, property, value) {
    const elements = document.querySelectorAll(selector);
    elements.forEach(el => {
      el.style[property] = value;
    });
  }

  // Set CSS variable
  setCSSVariable(name, value) {
    document.documentElement.style.setProperty(name, value);
  }

  // Apply theme (object of CSS variables)
  setTheme(theme) {
    this.currentTheme = { ...this.currentTheme, ...theme };

    Object.entries(theme).forEach(([key, value]) => {
      const varName = key.startsWith('--') ? key : `--${key}`;
      document.documentElement.style.setProperty(varName, value);
    });

    this.emit('themeChanged', theme);
  }

  // Inject CSS string
  injectCSS(css) {
    const style = document.createElement('style');
    style.setAttribute('data-preview-sdk', 'true');
    style.textContent = css;
    document.head.appendChild(style);
  }

  // Set CSS for specific selector
  setCSS(cssRules) {
    const style = document.createElement('style');
    style.setAttribute('data-preview-sdk', 'dynamic');

    let cssText = '';
    Object.entries(cssRules).forEach(([selector, rules]) => {
      cssText += `${selector} {\n`;
      Object.entries(rules).forEach(([prop, value]) => {
        const cssProp = prop.replace(/([A-Z])/g, '-$1').toLowerCase();
        cssText += `  ${cssProp}: ${value};\n`;
      });
      cssText += '}\n';
    });

    style.textContent = cssText;
    document.head.appendChild(style);
  }

  // Execute JavaScript
  executeJS(code) {
    try {
      // eslint-disable-next-line no-eval
      eval(code);
    } catch (e) {
      console.error('[PreviewSDK] JS execution error:', e);
    }
  }

  // Get current computed style
  getComputedStyle(selector) {
    const element = document.querySelector(selector);
    return element ? window.getComputedStyle(element) : null;
  }

  // Get CSS variable value
  getCSSVariable(name) {
    const varName = name.startsWith('--') ? name : `--${name}`;
    return getComputedStyle(document.documentElement).getPropertyValue(varName).trim();
  }

  // Event system
  on(event, callback) {
    if (!this.listeners.has(event)) {
      this.listeners.set(event, []);
    }
    this.listeners.get(event).push(callback);
  }

  emit(event, data) {
    const callbacks = this.listeners.get(event) || [];
    callbacks.forEach(cb => cb(data));
  }

  // Utility: Apply design tokens
  applyDesignTokens(tokens) {
    const theme = {};

    // Convert design tokens to CSS variables
    Object.entries(tokens).forEach(([key, value]) => {
      // Handle nested objects
      if (typeof value === 'object' && !Array.isArray(value)) {
        Object.entries(value).forEach(([subKey, subValue]) => {
          theme[`--${key}-${subKey}`] = subValue;
        });
      } else {
        theme[`--${key}`] = value;
      }
    });

    this.setTheme(theme);
  }

  // Get current state
  getState() {
    return {
      theme: this.currentTheme,
      url: window.location.href,
      title: document.title,
    };
  }
}

// Auto-initialize if in browser
if (typeof window !== 'undefined') {
  window.__previewSDK = new PreviewSDK();
}

export default PreviewSDK;
