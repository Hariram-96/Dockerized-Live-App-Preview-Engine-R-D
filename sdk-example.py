#!/usr/bin/env python3
"""
Preview SDK Example - Control preview screens in real-time

Examples of how to use the SDK to change colors, styles, and themes
"""

import requests
import time

API_BASE = "http://localhost/api/preview"
PREVIEW_ID = "your-preview-id"  # Replace with actual preview ID


def send_command(command_type, payload):
    """Send SDK command to preview"""
    response = requests.post(
        f"{API_BASE}/sdk/command",
        params={"preview_id": PREVIEW_ID, "command_type": command_type},
        json=payload
    )
    return response.json()


def set_color(selector, property, value):
    """Change color of specific elements"""
    return send_command("setColor", {
        "selector": selector,
        "property": property,
        "value": value
    })


def set_css_variable(name, value):
    """Set CSS variable"""
    return send_command("setCSSVariable", {
        "name": name,
        "value": value
    })


def set_theme(theme):
    """Apply theme (multiple CSS variables)"""
    return send_command("setTheme", {"theme": theme})


def inject_css(css):
    """Inject custom CSS"""
    return send_command("injectCSS", {"css": css})


def execute_js(code):
    """Execute JavaScript in preview"""
    return send_command("executeJS", {"code": code})


# ============================================
# Example 1: Change text color
# ============================================
def example_change_text_color():
    print("Example 1: Change text color")

    # Change all h1 elements to red
    result = set_color("h1", "color", "#ff0000")
    print(f"✅ Changed h1 color: {result}")

    time.sleep(2)

    # Change back to blue
    set_color("h1", "color", "#0000ff")
    print("✅ Changed h1 color to blue")


# ============================================
# Example 2: Update CSS variables
# ============================================
def example_css_variables():
    print("\nExample 2: Update CSS variables")

    # Change primary color
    set_css_variable("--color-primary", "#ff6b6b")
    print("✅ Changed primary color")

    time.sleep(2)

    # Change background
    set_css_variable("--bg-canvas", "#1a1a1a")
    print("✅ Changed background")


# ============================================
# Example 3: Apply complete theme
# ============================================
def example_apply_theme():
    print("\nExample 3: Apply complete theme")

    dark_theme = {
        "--color-primary": "#3b82f6",
        "--color-background": "#0f1117",
        "--color-foreground": "#ffffff",
        "--color-accent": "#8b5cf6",
    }

    set_theme(dark_theme)
    print("✅ Applied dark theme")

    time.sleep(3)

    light_theme = {
        "--color-primary": "#2563eb",
        "--color-background": "#ffffff",
        "--color-foreground": "#000000",
        "--color-accent": "#7c3aed",
    }

    set_theme(light_theme)
    print("✅ Applied light theme")


# ============================================
# Example 4: Inject custom CSS
# ============================================
def example_inject_css():
    print("\nExample 4: Inject custom CSS")

    css = """
    .custom-highlight {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
    }

    body {
        transition: all 0.3s ease;
    }
    """

    inject_css(css)
    print("✅ Injected custom CSS")


# ============================================
# Example 5: Execute JavaScript
# ============================================
def example_execute_js():
    print("\nExample 5: Execute JavaScript")

    code = """
    // Add pulsing animation to buttons
    const buttons = document.querySelectorAll('button');
    buttons.forEach(btn => {
        btn.style.animation = 'pulse 2s infinite';
    });

    // Add CSS animation
    const style = document.createElement('style');
    style.textContent = `
        @keyframes pulse {
            0%, 100% { transform: scale(1); }
            50% { transform: scale(1.05); }
        }
    `;
    document.head.appendChild(style);

    console.log('✅ Animation applied!');
    """

    execute_js(code)
    print("✅ Executed JavaScript")


# ============================================
# Example 6: Live color animation
# ============================================
def example_color_animation():
    print("\nExample 6: Live color animation")

    colors = ["#ff6b6b", "#4ecdc4", "#45b7d1", "#f7b731", "#5f27cd"]

    for i, color in enumerate(colors):
        print(f"  Color {i+1}/{len(colors)}: {color}")
        set_css_variable("--color-primary", color)
        time.sleep(1)

    print("✅ Animation complete")


# ============================================
# Example 7: Design system preview
# ============================================
def example_design_system():
    print("\nExample 7: Design system preview")

    design_tokens = {
        # Colors
        "--color-primary": "#3b82f6",
        "--color-secondary": "#8b5cf6",
        "--color-success": "#10b981",
        "--color-warning": "#f59e0b",
        "--color-danger": "#ef4444",

        # Typography
        "--font-sans": "Inter, system-ui, sans-serif",
        "--font-mono": "JetBrains Mono, monospace",

        # Spacing
        "--spacing-xs": "0.25rem",
        "--spacing-sm": "0.5rem",
        "--spacing-md": "1rem",
        "--spacing-lg": "1.5rem",
        "--spacing-xl": "2rem",

        # Border radius
        "--radius-sm": "0.25rem",
        "--radius-md": "0.5rem",
        "--radius-lg": "1rem",
    }

    set_theme(design_tokens)
    print("✅ Applied design system tokens")


# ============================================
# Main
# ============================================
if __name__ == "__main__":
    print("=" * 50)
    print("Preview SDK Examples")
    print("=" * 50)
    print(f"Preview ID: {PREVIEW_ID}")
    print(f"API Base: {API_BASE}")
    print("=" * 50)

    # Check if preview exists
    if PREVIEW_ID == "your-preview-id":
        print(f"\n❌ Error: Please update PREVIEW_ID in the script first")
        print("Create a preview with: curl -X POST http://localhost/api/preview/create -d '{}'")
        exit(1)

    try:
        response = requests.get(f"{API_BASE}/{PREVIEW_ID}")
        if response.status_code != 200:
            print(f"\n❌ Error: Preview '{PREVIEW_ID}' not found")
            print("Create a preview with: curl -X POST http://localhost/api/preview/create -d '{}'")
            exit(1)
    except requests.exceptions.RequestException as e:
        print(f"\n❌ Error: Cannot connect to API: {e}")
        exit(1)

    # Run examples
    try:
        example_change_text_color()
        example_css_variables()
        example_apply_theme()
        example_inject_css()
        example_execute_js()
        example_color_animation()
        example_design_system()

        print("\n" + "=" * 50)
        print("✅ All examples completed!")
        print("=" * 50)

    except KeyboardInterrupt:
        print("\n\n⚠️  Interrupted by user")
    except Exception as e:
        print(f"\n\n❌ Error: {e}")
