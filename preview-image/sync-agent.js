const http = require('http');
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const DIR = '/app/project';
const PORT = 3001;

// Cache for installed packages check (avoid filesystem calls)
const packageCache = new Map();

// Command queue for SDK
const commandQueue = [];

function send(res, code, data) {
  res.writeHead(code, {
    'Content-Type': 'application/json',
    'Access-Control-Allow-Origin': '*',
    'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
    'Access-Control-Allow-Headers': 'Content-Type',
  });
  res.end(JSON.stringify(data));
}

function body(req) {
  return new Promise((resolve, reject) => {
    let data = '';
    req.on('data', c => data += c);
    req.on('end', () => {
      try { resolve(JSON.parse(data)); }
      catch (e) { reject(e); }
    });
    req.on('error', reject);
  });
}

function listFiles(dir, base = '') {
  let files = [];
  try {
    for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
      if (entry.name === 'node_modules' || entry.name === '.git') continue;
      const rel = path.join(base, entry.name);
      if (entry.isDirectory()) {
        files = files.concat(listFiles(path.join(dir, entry.name), rel));
      } else {
        files.push(rel);
      }
    }
  } catch (e) {
    console.error(`[listFiles] Error: ${e.message}`);
  }
  return files;
}

// Optimized: Compile regex patterns once
const IMPORT_PATTERNS = [
  /import\s+(?:[\w\s{},*]*\s+from\s+)?['"]([^'"]+)['"]/g,  // ES6 imports
  /require\s*\(['"]([^'"]+)['"]\)/g,                        // CommonJS
  /import\s*\(['"]([^'"]+)['"]\)/g,                         // Dynamic imports
];

const NODE_BUILTINS = new Set([
  'fs', 'path', 'http', 'https', 'url', 'util', 'stream', 'crypto',
  'events', 'buffer', 'querystring', 'child_process', 'os', 'net',
  'dns', 'tls', 'readline', 'zlib', 'assert', 'process', 'cluster',
  'node:fs', 'node:path', 'node:http', 'node:https', 'node:crypto'
]);

/**
 * Extract package names from import statements (optimized)
 */
function extractImports(content) {
  const imports = new Set();

  for (const pattern of IMPORT_PATTERNS) {
    pattern.lastIndex = 0; // Reset regex
    let match;
    while ((match = pattern.exec(content)) !== null) {
      imports.add(match[1]);
    }
  }

  return Array.from(imports);
}

/**
 * Get the base package name (optimized)
 */
function getPackageName(importPath) {
  // Skip relative/absolute paths
  if (importPath[0] === '.' || importPath[0] === '/') return null;

  // Skip Node.js built-ins
  const firstPart = importPath.split('/')[0];
  if (NODE_BUILTINS.has(firstPart) || NODE_BUILTINS.has(importPath)) return null;

  // Handle scoped packages: @scope/package
  if (importPath[0] === '@') {
    const parts = importPath.split('/');
    return parts.length >= 2 ? `${parts[0]}/${parts[1]}` : null;
  }

  // Regular package: take first segment
  return firstPart;
}

/**
 * Check if a package is installed (with caching)
 */
function isPackageInstalled(packageName) {
  if (!packageName) return true;

  // Check cache first
  if (packageCache.has(packageName)) {
    return packageCache.get(packageName);
  }

  try {
    const modulePath = path.join(DIR, 'node_modules', packageName);
    const exists = fs.existsSync(modulePath);
    packageCache.set(packageName, exists);
    return exists;
  } catch (e) {
    return false;
  }
}

/**
 * Detect missing packages from file contents (optimized)
 */
function detectMissingPackages(files) {
  const allImports = new Set();
  const missingPackages = new Set();

  // Extract all imports from JS/TS files only
  for (const file of files) {
    if (!file.content) continue;

    const ext = path.extname(file.path);
    if (!['.js', '.jsx', '.ts', '.tsx', '.mjs', '.cjs'].includes(ext)) continue;

    const imports = extractImports(file.content);
    for (const imp of imports) {
      const pkgName = getPackageName(imp);
      if (pkgName) allImports.add(pkgName);
    }
  }

  // Check which packages are missing
  for (const pkgName of allImports) {
    if (!isPackageInstalled(pkgName)) {
      missingPackages.add(pkgName);
    }
  }

  return Array.from(missingPackages);
}

/**
 * Auto-install missing packages (optimized with batch install)
 */
function autoInstallPackages(packages) {
  if (packages.length === 0) return { installed: [], skipped: [] };

  console.log(`[auto-install] Detected ${packages.length} missing package(s): ${packages.join(', ')}`);

  const installed = [];
  const skipped = [];

  try {
    // Batch install all packages at once
    const cmd = `cd ${DIR} && npm install ${packages.join(' ')} --no-save --loglevel=error`;
    console.log(`[auto-install] Installing...`);

    execSync(cmd, { timeout: 120000, encoding: 'utf-8' });

    // Clear cache for newly installed packages
    for (const pkg of packages) {
      packageCache.delete(pkg);

      if (isPackageInstalled(pkg)) {
        installed.push(pkg);
      } else {
        skipped.push(pkg);
      }
    }

    if (installed.length > 0) {
      console.log(`[auto-install] ✓ Installed: ${installed.join(', ')}`);
    }
    if (skipped.length > 0) {
      console.log(`[auto-install] ✗ Failed: ${skipped.join(', ')}`);
    }
  } catch (e) {
    console.error(`[auto-install] Error: ${e.message}`);
    skipped.push(...packages);
  }

  return { installed, skipped };
}

const server = http.createServer(async (req, res) => {
  // CORS preflight
  if (req.method === 'OPTIONS') return send(res, 200, {});

  // Health check
  if (req.method === 'GET' && req.url === '/health') {
    return send(res, 200, {
      status: 'ok',
      uptime: process.uptime(),
      cacheSize: packageCache.size
    });
  }

  // Write files with auto-install
  if (req.method === 'POST' && req.url === '/files') {
    try {
      const { files } = await body(req);

      // Step 1: Detect missing packages
      const missingPackages = detectMissingPackages(files);
      let autoInstallResult = { installed: [], skipped: [] };

      // Step 2: Auto-install if needed
      if (missingPackages.length > 0) {
        autoInstallResult = autoInstallPackages(missingPackages);
      }

      // Step 3: Write files
      const results = [];
      for (const f of files) {
        const fp = path.join(DIR, f.path);
        fs.mkdirSync(path.dirname(fp), { recursive: true });

        if (f.content === null) {
          if (fs.existsSync(fp)) fs.unlinkSync(fp);
          results.push({ path: f.path, action: 'deleted' });
        } else {
          fs.writeFileSync(fp, f.content, 'utf-8');
          results.push({ path: f.path, action: 'written' });
        }
      }

      send(res, 200, {
        success: true,
        results,
        autoInstall: {
          detected: missingPackages,
          installed: autoInstallResult.installed,
          skipped: autoInstallResult.skipped,
        }
      });
    } catch (e) {
      console.error(`[/files] Error: ${e.message}`);
      send(res, 500, { error: e.message });
    }
    return;
  }

  // List files
  if (req.method === 'GET' && req.url === '/files') {
    return send(res, 200, { files: listFiles(DIR) });
  }

  // Read a single file
  if (req.method === 'GET' && req.url.startsWith('/file?')) {
    try {
      const params = new URLSearchParams(req.url.split('?')[1]);
      const filePath = params.get('path');
      if (!filePath) return send(res, 400, { error: 'path required' });

      const fp = path.join(DIR, filePath);
      if (!fs.existsSync(fp)) return send(res, 404, { error: 'not found' });

      return send(res, 200, {
        path: filePath,
        content: fs.readFileSync(fp, 'utf-8')
      });
    } catch (e) {
      return send(res, 500, { error: e.message });
    }
  }

  // Install packages (manual)
  if (req.method === 'POST' && req.url === '/install') {
    try {
      const { packages } = await body(req);
      const cmd = packages.length > 0
        ? `cd ${DIR} && npm install ${packages.join(' ')}`
        : `cd ${DIR} && npm install`;

      const output = execSync(cmd, { timeout: 120000, encoding: 'utf-8' });

      // Clear cache after manual install
      packageCache.clear();

      send(res, 200, { success: true, output });
    } catch (e) {
      send(res, 500, { error: e.message });
    }
    return;
  }

  // SDK Commands - Send commands to preview
  if (req.method === 'POST' && req.url === '/sdk/command') {
    try {
      const command = await body(req);
      commandQueue.push(command);

      // Keep only last 10 commands
      if (commandQueue.length > 10) {
        commandQueue.shift();
      }

      send(res, 200, { success: true, queued: commandQueue.length });
    } catch (e) {
      send(res, 500, { error: e.message });
    }
    return;
  }

  // SDK Commands - Get pending commands (polling)
  if (req.method === 'GET' && req.url === '/commands') {
    const commands = [...commandQueue];
    commandQueue.length = 0; // Clear queue
    return send(res, 200, commands);
  }

  send(res, 404, { error: 'Not found' });
});

server.listen(PORT, '0.0.0.0', () => {
  console.log(`[sync-agent] Ready on port ${PORT}`);
  console.log(`[sync-agent] Auto-install enabled`);
});
