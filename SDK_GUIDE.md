# Preview SDK - Real-Time Control

Control your preview screens in real-time - change colors, styles, themes, and execute JavaScript remotely.

## ✨ Features

- **Change colors** - Update text, backgrounds, borders instantly
- **CSS variables** - Modify design tokens dynamically
- **Apply themes** - Switch between light/dark/custom themes
- **Inject CSS** - Add custom styles on the fly
- **Execute JS** - Run JavaScript in the preview
- **Real-time updates** - See changes instantly (1s polling)

---

## 🚀 Quick Start

### 1. Create a Preview
```bash
curl -X POST http://localhost/api/preview/create

# Response: {"id": "abc123", "preview_url": "http://preview-abc123.localhost"}
```

### 2. Send SDK Commands
```bash
# Change text color
curl -X POST "http://localhost/api/preview/sdk/command?preview_id=abc123&command_type=setColor" \
  -H "Content-Type: application/json" \
  -d '{"selector": "h1", "property": "color", "value": "#ff0000"}'

# Set CSS variable
curl -X POST "http://localhost/api/preview/sdk/command?preview_id=abc123&command_type=setCSSVariable" \
  -H "Content-Type: application/json" \
  -d '{"name": "--color-primary", "value": "#3b82f6"}'
```

---

## 📚 SDK Commands

### 1. Set Color
Change color of specific elements:
```bash
POST /api/preview/sdk/command?preview_id={id}&command_type=setColor
{
  "selector": "h1",
  "property": "color",
  "value": "#ff0000"
}
```

### 2. Set CSS Variable
Update CSS custom properties:
```bash
POST /api/preview/sdk/command?preview_id={id}&command_type=setCSSVariable
{
  "name": "--color-primary",
  "value": "#3b82f6"
}
```

### 3. Set Theme
Apply multiple CSS variables at once:
```bash
POST /api/preview/sdk/command?preview_id={id}&command_type=setTheme
{
  "theme": {
    "--color-primary": "#3b82f6",
    "--color-background": "#0f1117",
    "--color-foreground": "#ffffff"
  }
}
```

### 4. Inject CSS
Add custom CSS:
```bash
POST /api/preview/sdk/command?preview_id={id}&command_type=injectCSS
{
  "css": ".custom { color: red; font-weight: bold; }"
}
```

### 5. Execute JavaScript
Run custom JavaScript:
```bash
POST /api/preview/sdk/command?preview_id={id}&command_type=executeJS
{
  "code": "document.body.style.backgroundColor = '#000'"
}
```

### 6. Reload
Reload the preview:
```bash
POST /api/preview/sdk/command?preview_id={id}&command_type=reload
{}
```

---

## 🐍 Python SDK Example

```python
import requests

API_BASE = "http://localhost/api/preview"
PREVIEW_ID = "abc123"

def send_command(command_type, payload):
    response = requests.post(
        f"{API_BASE}/sdk/command",
        params={"preview_id": PREVIEW_ID, "command_type": command_type},
        json=payload
    )
    return response.json()

# Change text color
send_command("setColor", {
    "selector": "h1",
    "property": "color",
    "value": "#ff0000"
})

# Apply theme
send_command("setTheme", {
    "theme": {
        "--color-primary": "#3b82f6",
        "--bg-canvas": "#ffffff"
    }
})
```

See [sdk-example.py](sdk-example.py) for complete examples!

---

## 🎨 Use Cases

### 1. Design System Testing
```python
# Test different color combinations
colors = ["#ff6b6b", "#4ecdc4", "#45b7d1"]
for color in colors:
    send_command("setCSSVariable", {
        "name": "--color-primary",
        "value": color
    })
    time.sleep(2)
```

### 2. AI-Powered Design
```python
# LLM generates color scheme
llm_response = "primary: #3b82f6, accent: #8b5cf6"
colors = parse_colors(llm_response)

send_command("setTheme", {"theme": colors})
```

### 3. A/B Testing
```python
# Test variant A
send_command("setTheme", {"theme": theme_a})
metrics_a = measure_engagement()

# Test variant B
send_command("setTheme", {"theme": theme_b})
metrics_b = measure_engagement()
```

### 4. Live Customization
```python
# User picks colors in real-time
def on_color_change(color):
    send_command("setCSSVariable", {
        "name": "--color-primary",
        "value": color
    })
```

---

## 🏗️ How It Works

### Architecture

```
Your Code/API
     ↓
POST /api/preview/sdk/command
     ↓
Orchestrator → Container sync-agent (port 3001)
     ↓
Command queue (in-memory array)
     ↓
Preview SDK polls /___sync/commands (every 1s)
     ↓
Executes command (changes DOM/CSS)
     ↓
User sees changes instantly
```

### Polling Mechanism

The SDK in the preview (index.html) polls for commands:

```javascript
// Runs in the preview browser
setInterval(async () => {
  const res = await fetch('/___sync/commands');
  const cmds = await res.json();
  cmds.forEach(cmd => executeCommand(cmd));
}, 1000);
```

---

## 🔧 Advanced Usage

### Custom Commands

Send custom commands:
```bash
curl -X POST "/api/preview/sdk/command?preview_id=abc123&command_type=custom" \
  -d '{"action": "highlight", "element": ".button"}'
```

Handle in preview:
```javascript
// Add to preview-sdk.js
case 'custom':
  if (payload.action === 'highlight') {
    document.querySelector(payload.element).classList.add('highlight');
  }
  break;
```

### Batching Commands

```python
commands = [
    ("setCSSVariable", {"name": "--color-primary", "value": "#3b82f6"}),
    ("setCSSVariable", {"name": "--color-accent", "value": "#8b5cf6"}),
    ("injectCSS", {"css": ".new-class { color: red; }"}),
]

for cmd_type, payload in commands:
    send_command(cmd_type, payload)
```

---

## 📊 Performance

- **Polling interval**: 1 second
- **Command execution**: < 10ms
- **Visual update**: Instant (CSS changes)
- **Network overhead**: ~1KB/s per preview

### Optimization Tips

1. **Batch related commands** - Send multiple CSS variables as one theme
2. **Use CSS variables** - Faster than injecting new CSS
3. **Minimize JS execution** - Prefer CSS for styling
4. **Cache themes** - Pre-define common themes

---

## 🐛 Troubleshooting

### Commands not working?

**Check preview is running:**
```bash
docker ps | grep preview-{id}
docker logs preview-{id}
```

**Check SDK loaded:**
```bash
curl http://preview-{id}.localhost
# Should include <script> with PreviewSDK
```

**Test sync endpoint:**
```bash
curl http://preview-{id}.localhost/___sync/commands
# Should return: []
```

### Commands delayed?

The SDK polls every 1 second. Commands execute within 1-2 seconds of sending.

---

## 🎯 Examples

Run the complete example script:

```bash
# 1. Create a preview
curl -X POST http://localhost/api/preview/create
# Get preview_id from response

# 2. Update PREVIEW_ID in sdk-example.py
vim sdk-example.py

# 3. Run examples
python3 sdk-example.py
```

Examples include:
- ✅ Change text colors
- ✅ Update CSS variables
- ✅ Apply themes
- ✅ Inject custom CSS
- ✅ Execute JavaScript
- ✅ Live color animation
- ✅ Design system preview

---

## 🚀 Next Steps

### Upgrade to WebSocket

For sub-second latency, upgrade from polling to WebSocket:

```javascript
// In preview-sdk.js
const ws = new WebSocket('ws://localhost/___sync/ws');
ws.onmessage = (event) => {
  const cmd = JSON.parse(event.data);
  executeCommand(cmd);
};
```

### Add Response Feedback

Get feedback from preview:

```javascript
// After executing command
fetch('/___sync/feedback', {
  method: 'POST',
  body: JSON.stringify({
    command: cmd,
    success: true,
    computedStyle: getComputedStyle(element)
  })
});
```

---

## 📝 Summary

**SDK Capabilities:**
- ✅ Change colors, fonts, styles
- ✅ Update CSS variables
- ✅ Apply themes instantly
- ✅ Inject custom CSS
- ✅ Execute JavaScript
- ✅ Real-time updates (1s latency)

**Perfect for:**
- 🎨 Design system testing
- 🤖 AI-powered design tools
- 📊 A/B testing
- 🎭 Live customization
- 📚 Interactive tutorials

**Status**: ✅ Implemented and ready to use!
