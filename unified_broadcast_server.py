from flask import Flask, request, jsonify, render_template_string, redirect, url_for, session
import sqlite3
import os
import requests
import base64
from datetime import datetime, timedelta
from functools import wraps

app = Flask(__name__)
app.secret_key = 'your-super-secret-key-change-in-production-2024'  # Change this in production

# Database initialization
DATABASE_PATH = 'broadcast_system.db'

# Global variables for heartbeat tracking (from original server.py)
active_servers = {}

# GitHub config (from original server.py)
GITHUB_TOKEN = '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'
GITHUB_URL = 'https://api.github.com/repos/cgpt2025/broadcast/contents/remote_status.txt'
HEADERS = {'Authorization': f'token {GITHUB_TOKEN}'}

def fetch_remote_status():
    """Fetch remote status from GitHub (from original server.py)"""
    try:
        response = requests.get(GITHUB_URL, headers=HEADERS)
        if response.status_code == 200:
            content = response.json()
            raw = base64.b64decode(content['content']).decode('utf-8')
            return raw.strip()
        else:
            return f"Error: GitHub responded with status code {response.status_code}"
    except Exception as e:
        return f"Error: {str(e)}"

def init_database():
    """Initialize SQLite database with required tables"""
    conn = sqlite3.connect(DATABASE_PATH)
    cursor = conn.cursor()

    # Create broadcast_config table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS broadcast_config (
            id INTEGER PRIMARY KEY,
            broadcast_url TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create allowed_clients table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS allowed_clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_ip TEXT UNIQUE,
            hostname TEXT,
            added_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Create broadcast_all flag table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS broadcast_settings (
            id INTEGER PRIMARY KEY,
            broadcast_all BOOLEAN DEFAULT FALSE,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Insert initial records if they don't exist with default URL
    default_url = r"\\\10.133.115.50\Soft & Data folder\PRD DISPLAY BROADCAST\res\training-video-english.html"
    cursor.execute('INSERT OR IGNORE INTO broadcast_config (id, broadcast_url) VALUES (1, ?)', (default_url,))
    cursor.execute('INSERT OR IGNORE INTO broadcast_settings (id, broadcast_all) VALUES (1, FALSE)')

    conn.commit()
    conn.close()

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

# Authentication decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'authenticated' not in session or not session['authenticated']:
            if request.is_json:
                return jsonify({'success': False, 'message': 'Authentication required'}), 401
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

# Configuration
CONFIG = {
    'USERNAME': 'admin',
    'PASSWORD': 'Admin#4545'
}

# Login page HTML
LOGIN_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Broadcast System - Login</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <style>
        body { 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            height: 100vh;
            display: flex;
            align-items: center;
            justify-content: center;
        }
        .login-card { 
            max-width: 400px; 
            width: 100%;
            background: white;
            border-radius: 15px;
            box-shadow: 0 0 30px rgba(0,0,0,0.3);
        }
        .card-header { 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
            color: white; 
            border-radius: 15px 15px 0 0 !important;
        }
        .btn-login { 
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            border: none;
        }
    </style>
</head>
<body>
    <div class="login-card card">
        <div class="card-header text-center p-4">
            <h3><i class="fas fa-broadcast-tower"></i> Broadcast System</h3>
            <p class="mb-0">Please sign in to continue</p>
        </div>
        <div class="card-body p-4">
            {% if error %}
            <div class="alert alert-danger" role="alert">
                {{ error }}
            </div>
            {% endif %}
            <form method="POST">
                <div class="mb-3">
                    <label for="username" class="form-label">Username</label>
                    <input type="text" class="form-control" id="username" name="username" required>
                </div>
                <div class="mb-3">
                    <label for="password" class="form-label">Password</label>
                    <input type="password" class="form-control" id="password" name="password" required>
                </div>
                <button type="submit" class="btn btn-login text-white w-100">Sign In</button>
            </form>
        </div>
    </div>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
</body>
</html>
"""
# Main dashboard HTML
DASHBOARD_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Digital Broadcast Management System</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        body { background-color: #f8f9fa; }
        .header { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; padding: 20px 0; margin-bottom: 30px; }
        .card { box-shadow: 0 0 20px rgba(0,0,0,0.1); border: none; margin-bottom: 25px; }
        .card-header { background-color: #f8f9fa; font-weight: bold; }
        .client-item { padding: 10px; margin: 5px 0; border: 1px solid #dee2e6; border-radius: 8px; background: white; }
        .client-item:hover { background-color: #f8f9fa; }
        .btn-group-custom { margin-top: 15px; }
        .alert { margin-top: 15px; }
        .loading-spinner { display: none; }
        .client-checkbox { margin-right: 10px; }
        #statusMessages { min-height: 50px; }
        .logout-btn { color: white; text-decoration: none; }
        .logout-btn:hover { color: #f8f9fa; }
        .default-url-badge { background-color: #e8f5e8; color: #2d7738; padding: 2px 6px; border-radius: 3px; font-size: 0.8em; }
    </style>
</head>
<body>
    <div class="header">
        <div class="container">
            <div class="row">
                <div class="col-md-8">
                    <h1><i class="fas fa-broadcast-tower"></i> Digital Broadcast Management System</h1>
                </div>
                <div class="col-md-4 text-end">
                    <button id="refreshBtn" class="btn btn-light me-2">
                        <i class="fas fa-sync-alt"></i> Refresh
                    </button>
                    <a href="/logout" class="logout-btn">
                        <i class="fas fa-sign-out-alt"></i> Logout
                    </a>
                </div>
            </div>
        </div>
    </div>

    <div class="container">
        <!-- Status Messages -->
        <div id="statusMessages"></div>

        <div class="row">
            <!-- Broadcast Control Panel -->
            <div class="col-md-6">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-play-circle"></i> Broadcast Control</h5>
                    </div>
                    <div class="card-body">
                        <div class="mb-3">
                            <label for="broadcastUrl" class="form-label">
                                Broadcast URL 
                                <!--<span class="default-url-badge">Default URL Preset</span>-->
                            </label>
                            <input type="url" class="form-control" id="broadcastUrl" 
                                   placeholder="Loading default URL..." required>
                            <div class="form-text">
                                <i class="fas fa-info-circle"></i> 
                                Enter a URL to broadcast on client devices.
                            </div>
                        </div>

                        <div class="btn-group-custom">
                            <div class="row g-2">
                                <div class="col-6">
                                    <button id="broadcastAllBtn" class="btn btn-success w-100">
                                        <i class="fas fa-users"></i> Broadcast to All
                                    </button>
                                </div>
                                <div class="col-6">
                                    <button id="broadcastSelectedBtn" class="btn btn-primary w-100">
                                        <i class="fas fa-user-check"></i> Broadcast Selected
                                    </button>
                                </div>
                                <div class="col-12">
                                    <button id="stopBroadcastBtn" class="btn btn-danger w-100">
                                        <i class="fas fa-stop"></i> Stop Broadcasting
                                    </button>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <!-- Active Clients Panel -->
            <div class="col-md-6">
                <div class="card">
                    <div class="card-header d-flex justify-content-between">
                        <h5><i class="fas fa-desktop"></i> Active Clients</h5>
                        <div>
                            <button id="selectAllBtn" class="btn btn-sm btn-outline-primary">Select All</button>
                            <button id="deselectAllBtn" class="btn btn-sm btn-outline-secondary">Deselect All</button>
                        </div>
                    </div>
                    <div class="card-body">
                        <div id="clientsLoading" class="text-center loading-spinner">
                            <i class="fas fa-spinner fa-spin"></i> Loading clients...
                        </div>
                        <div id="noClients" class="text-center text-muted" style="display: none;">
                            <i class="fas fa-exclamation-triangle"></i> No active clients found
                        </div>
                        <div id="clientsList"></div>
                    </div>
                </div>
            </div>
        </div>

        <!-- System Status -->
        <div class="row">
            <div class="col-12">
                <div class="card">
                    <div class="card-header">
                        <h5><i class="fas fa-info-circle"></i> System Status</h5>
                    </div>
                    <div class="card-body">
                        <div id="systemStatus" class="alert alert-info">
                            <i class="fas fa-spinner fa-spin"></i> Checking system status...
                        </div>
                    </div>
                </div>
            </div>
        </div>
    </div>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.1.3/dist/js/bootstrap.bundle.min.js"></script>
    <script>
        class BroadcastManager {
            constructor() {
                this.clients = [];
                this.selectedClients = new Set();
                this.pollingInterval = null;

                this.initializeElements();
                this.attachEventListeners();
                this.startApplication();
            }

            initializeElements() {
                this.elements = {
                    broadcastUrl: document.getElementById('broadcastUrl'),
                    broadcastAllBtn: document.getElementById('broadcastAllBtn'),
                    broadcastSelectedBtn: document.getElementById('broadcastSelectedBtn'),
                    stopBroadcastBtn: document.getElementById('stopBroadcastBtn'),
                    refreshBtn: document.getElementById('refreshBtn'),
                    selectAllBtn: document.getElementById('selectAllBtn'),
                    deselectAllBtn: document.getElementById('deselectAllBtn'),
                    systemStatus: document.getElementById('systemStatus'),
                    statusMessages: document.getElementById('statusMessages'),
                    clientsList: document.getElementById('clientsList'),
                    clientsLoading: document.getElementById('clientsLoading'),
                    noClients: document.getElementById('noClients')
                };
            }

            attachEventListeners() {
                this.elements.broadcastAllBtn.addEventListener('click', () => this.broadcastToAll());
                this.elements.broadcastSelectedBtn.addEventListener('click', () => this.broadcastToSelected());
                this.elements.stopBroadcastBtn.addEventListener('click', () => this.stopBroadcast());
                this.elements.refreshBtn.addEventListener('click', () => this.refreshClients());
                this.elements.selectAllBtn.addEventListener('click', () => this.selectAllClients());
                this.elements.deselectAllBtn.addEventListener('click', () => this.deselectAllClients());
            }

            async startApplication() {
                await this.refreshClients();
                await this.loadCurrentBroadcast();
                this.startPolling();
            }

            startPolling() {
                this.pollingInterval = setInterval(() => {
                    this.refreshClients();
                }, 30000);
            }

            showMessage(message, type = 'info') {
                const alertClass = {
                    'success': 'alert-success',
                    'error': 'alert-danger', 
                    'warning': 'alert-warning',
                    'info': 'alert-info'
                }[type];

                const icon = {
                    'success': 'fa-check-circle',
                    'error': 'fa-exclamation-triangle',
                    'warning': 'fa-exclamation-circle',
                    'info': 'fa-info-circle'
                }[type];

                this.elements.statusMessages.innerHTML = `
                    <div class="alert ${alertClass} alert-dismissible fade show" role="alert">
                        <i class="fas ${icon}"></i> ${message}
                        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
                    </div>
                `;
            }

            async loadCurrentBroadcast() {
                try {
                    const response = await fetch('/api/current-broadcast');
                    const data = await response.json();

                    if (data.success && data.broadcast_url) {
                        this.elements.broadcastUrl.value = data.broadcast_url;
                        this.elements.broadcastUrl.placeholder = "Default URL loaded";
                        console.log('Loaded default URL:', data.broadcast_url);
                    } else {
                        this.elements.broadcastUrl.placeholder = "Enter broadcast URL";
                    }
                } catch (error) {
                    console.log('Error loading current broadcast URL:', error);
                    this.elements.broadcastUrl.placeholder = "Enter broadcast URL";
                }
            }

            async refreshClients() {
                try {
                    this.elements.clientsLoading.style.display = 'block';
                    this.elements.noClients.style.display = 'none';

                    const response = await fetch('/api/clients');
                    const data = await response.json();

                    if (data.success) {
                        this.clients = data.clients;
                        this.renderClientsList();
                        this.updateSystemStatus('success', `Found ${this.clients.length} active clients`);
                    } else {
                        throw new Error(data.message || 'Failed to fetch clients');
                    }
                } catch (error) {
                    console.error('Error refreshing clients:', error);
                    this.showMessage(`Error refreshing clients: ${error.message}`, 'error');
                    this.updateSystemStatus('error', 'Failed to connect to server');
                    this.clients = [];
                    this.renderClientsList();
                } finally {
                    this.elements.clientsLoading.style.display = 'none';
                }
            }

            renderClientsList() {
                if (this.clients.length === 0) {
                    this.elements.noClients.style.display = 'block';
                    this.elements.clientsList.innerHTML = '';
                    return;
                }

                const clientsHtml = this.clients.map(client => `
                    <div class="client-item">
                        <div class="form-check">
                            <input class="form-check-input client-checkbox" type="checkbox" 
                                   value="${client.ip}" id="client_${client.ip}">
                            <label class="form-check-label" for="client_${client.ip}">
                                <strong>${client.hostname}</strong> - ${client.ip}
                                <br><small class="text-muted">Last seen: ${client.last_seen}</small>
                            </label>
                        </div>
                    </div>
                `).join('');

                this.elements.clientsList.innerHTML = clientsHtml;

                document.querySelectorAll('.client-checkbox').forEach(checkbox => {
                    checkbox.addEventListener('change', (e) => {
                        if (e.target.checked) {
                            this.selectedClients.add(e.target.value);
                        } else {
                            this.selectedClients.delete(e.target.value);
                        }
                    });
                });
            }

            selectAllClients() {
                document.querySelectorAll('.client-checkbox').forEach(checkbox => {
                    checkbox.checked = true;
                    this.selectedClients.add(checkbox.value);
                });
            }

            deselectAllClients() {
                document.querySelectorAll('.client-checkbox').forEach(checkbox => {
                    checkbox.checked = false;
                });
                this.selectedClients.clear();
            }

            updateSystemStatus(type, message) {
                const statusClass = {
                    'success': 'alert-success',
                    'error': 'alert-danger',
                    'warning': 'alert-warning',
                    'info': 'alert-info'
                }[type];

                const icon = {
                    'success': 'fa-check-circle',
                    'error': 'fa-exclamation-triangle', 
                    'warning': 'fa-exclamation-circle',
                    'info': 'fa-info-circle'
                }[type];

                this.elements.systemStatus.className = `alert ${statusClass}`;
                this.elements.systemStatus.innerHTML = `<i class="fas ${icon}"></i> ${message}`;
            }

            async broadcastToAll() {
                const url = this.elements.broadcastUrl.value.trim();
                if (!url) {
                    this.showMessage('Please enter a URL to broadcast', 'warning');
                    return;
                }

                try {
                    const response = await fetch('/api/broadcast/all', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ url })
                    });

                    const data = await response.json();

                    if (data.success) {
                        this.showMessage(data.message, 'success');
                        this.selectAllClients();
                    } else {
                        throw new Error(data.message);
                    }
                } catch (error) {
                    this.showMessage(`Broadcast failed: ${error.message}`, 'error');
                }
            }

            async broadcastToSelected() {
                const url = this.elements.broadcastUrl.value.trim();
                if (!url) {
                    this.showMessage('Please enter a URL to broadcast', 'warning');
                    return;
                }

                if (this.selectedClients.size === 0) {
                    this.showMessage('Please select at least one client', 'warning');
                    return;
                }

                try {
                    const response = await fetch('/api/broadcast/selected', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ 
                            url,
                            clients: Array.from(this.selectedClients)
                        })
                    });

                    const data = await response.json();

                    if (data.success) {
                        this.showMessage(data.message, 'success');
                    } else {
                        throw new Error(data.message);
                    }
                } catch (error) {
                    this.showMessage(`Broadcast failed: ${error.message}`, 'error');
                }
            }

            async stopBroadcast() {
                try {
                    const response = await fetch('/api/broadcast/stop', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' }
                    });

                    const data = await response.json();

                    if (data.success) {
                        this.showMessage(data.message, 'success');
                        this.deselectAllClients();
                        // URL is preserved - don't clear it
                        // this.elements.broadcastUrl.value = '';
                    } else {
                        throw new Error(data.message);
                    }
                } catch (error) {
                    this.showMessage(`Stop broadcast failed: ${error.message}`, 'error');
                }
            }
        }

        document.addEventListener('DOMContentLoaded', () => {
            new BroadcastManager();
        });
    </script>
</body>
</html>
"""

# ============================================================================
# ORIGINAL SERVER.PY ROUTES (Heartbeat functionality)
# ============================================================================

@app.route('/heartbeat', methods=['POST'])
def heartbeat():
    """Handle client heartbeat (from original server.py)"""
    data = request.get_json()
    ip = data.get('ip', request.remote_addr)
    hostname = data.get('hostname', 'unknown-host')

    active_servers[ip] = {
        "hostname": hostname,
        "last_seen": datetime.now()
    }

    return jsonify({'status': 'alive', 'ip': ip, 'hostname': hostname})

@app.route('/status', methods=['GET'])
def status():
    """Get active servers status (from original server.py)"""
    now = datetime.now()
    active_list = {
        ip: [info["hostname"], str(info["last_seen"])]
        for ip, info in active_servers.items()
        if now - info["last_seen"] < timedelta(seconds=60)
    }
    return jsonify(active_list)

@app.route('/system_status', methods=['GET'])
def get_system_status():
    """Get system status from GitHub (from original server.py)"""
    return jsonify({"status": fetch_remote_status()})

# ============================================================================
# NEW WEB INTERFACE ROUTES (Enhanced functionality)
# ============================================================================

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        if username == CONFIG['USERNAME'] and password == CONFIG['PASSWORD']:
            session['authenticated'] = True
            return redirect(url_for('index'))
        else:
            return render_template_string(LOGIN_HTML, error="Invalid username or password")

    return render_template_string(LOGIN_HTML)

@app.route('/logout')
def logout():
    """Logout and clear session"""
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
@login_required
def index():
    """Main dashboard page"""
    return render_template_string(DASHBOARD_HTML)

@app.route('/api/clients')
@login_required
def get_clients():
    """Fetch active clients (uses internal heartbeat data)"""
    try:
        now = datetime.now()
        clients = []

        # Use the in-memory active_servers data
        for ip, info in active_servers.items():
            if now - info["last_seen"] < timedelta(seconds=60):
                clients.append({
                    'hostname': info["hostname"],
                    'ip': ip,
                    'last_seen': str(info["last_seen"])
                })

        return jsonify({
            'success': True,
            'clients': clients,
            'message': f'Found {len(clients)} active clients'
        })

    except Exception as e:
        print(f"Error fetching clients: {e}")
        return jsonify({
            'success': False,
            'clients': [],
            'message': f'Error fetching clients: {str(e)}'
        }), 500

@app.route('/api/current-broadcast')
@login_required
def get_current_broadcast():
    """Get current broadcast URL"""
    try:
        conn = get_db_connection()
        result = conn.execute('SELECT broadcast_url FROM broadcast_config WHERE id = 1').fetchone()
        conn.close()

        if result and result['broadcast_url']:
            return jsonify({
                'success': True,
                'broadcast_url': result['broadcast_url']
            })
        else:
            return jsonify({
                'success': True,
                'broadcast_url': ''
            })

    except Exception as e:
        print(f"Error getting current broadcast: {e}")
        return jsonify({
            'success': False,
            'message': f'Error getting current broadcast: {str(e)}'
        }), 500

@app.route('/api/broadcast/all', methods=['POST'])
@login_required
def broadcast_to_all():
    """Start broadcast on all clients"""
    try:
        data = request.get_json()
        url = data.get('url', '').strip()

        if not url:
            return jsonify({
                'success': False,
                'message': 'URL is required'
            }), 400

        conn = get_db_connection()

        # Set broadcast URL
        conn.execute('UPDATE broadcast_config SET broadcast_url = ?, updated_at = ? WHERE id = 1',
                    (url, datetime.now()))

        # Set broadcast_all flag
        conn.execute('UPDATE broadcast_settings SET broadcast_all = ?, updated_at = ? WHERE id = 1',
                    (True, datetime.now()))

        # Clear specific allowed clients
        conn.execute('DELETE FROM allowed_clients')

        conn.commit()
        conn.close()

        return jsonify({
            'success': True,
            'message': f'Broadcasting "{url}" to all clients'
        })

    except Exception as e:
        print(f"Error in broadcast_to_all: {e}")
        return jsonify({
            'success': False,
            'message': f'Broadcast failed: {str(e)}'
        }), 500

@app.route('/api/broadcast/selected', methods=['POST'])
@login_required
def broadcast_to_selected():
    """Start broadcast on selected clients"""
    try:
        data = request.get_json()
        url = data.get('url', '').strip()
        selected_clients = data.get('clients', [])

        if not url:
            return jsonify({
                'success': False,
                'message': 'URL is required'
            }), 400

        if not selected_clients:
            return jsonify({
                'success': False,
                'message': 'At least one client must be selected'
            }), 400

        conn = get_db_connection()

        # Set broadcast URL
        conn.execute('UPDATE broadcast_config SET broadcast_url = ?, updated_at = ? WHERE id = 1',
                    (url, datetime.now()))

        # Clear broadcast_all flag
        conn.execute('UPDATE broadcast_settings SET broadcast_all = ?, updated_at = ? WHERE id = 1',
                    (False, datetime.now()))

        # Clear existing allowed clients
        conn.execute('DELETE FROM allowed_clients')

        # Add selected clients
        for client_ip in selected_clients:
            conn.execute('INSERT OR REPLACE INTO allowed_clients (client_ip) VALUES (?)',
                        (client_ip,))

        conn.commit()
        conn.close()

        return jsonify({
            'success': True,
            'message': f'Broadcasting "{url}" to {len(selected_clients)} selected clients'
        })

    except Exception as e:
        print(f"Error in broadcast_to_selected: {e}")
        return jsonify({
            'success': False,
            'message': f'Broadcast failed: {str(e)}'
        }), 500

@app.route('/api/broadcast/stop', methods=['POST'])
@login_required
def stop_broadcast():
    """Stop all broadcasting (but preserve the URL for next use)"""
    try:
        conn = get_db_connection()

        # DON'T clear broadcast URL - keep it for next use
        # Just clear the broadcast_all flag and allowed clients to stop broadcasting

        # Clear broadcast_all flag
        conn.execute('UPDATE broadcast_settings SET broadcast_all = ?, updated_at = ? WHERE id = 1',
                    (False, datetime.now()))

        # Clear allowed clients
        conn.execute('DELETE FROM allowed_clients')

        conn.commit()
        conn.close()

        return jsonify({
            'success': True,
            'message': 'Broadcasting stopped on all clients (URL preserved for next broadcast)'
        })

    except Exception as e:
        print(f"Error in stop_broadcast: {e}")
        return jsonify({
            'success': False,
            'message': f'Stop broadcast failed: {str(e)}'
        }), 500

# ============================================================================
# CLIENT API ROUTES (For client machines to check broadcast status)
# ============================================================================

@app.route('/api/client/broadcast-url', methods=['GET'])
def get_broadcast_url_for_client():
    """Get current broadcast URL for clients (no authentication required)"""
    try:
        client_ip = request.remote_addr

        conn = get_db_connection()

        # Get broadcast settings
        settings = conn.execute('SELECT broadcast_all FROM broadcast_settings WHERE id = 1').fetchone()
        broadcast_config = conn.execute('SELECT broadcast_url FROM broadcast_config WHERE id = 1').fetchone()

        # Check if broadcasting to all
        if settings and settings['broadcast_all']:
            url = broadcast_config['broadcast_url'] if broadcast_config else ''
            conn.close()
            return jsonify({
                'success': True,
                'broadcast_url': url,
                'allowed': True
            })

        # Check if client is specifically allowed
        allowed = conn.execute('SELECT * FROM allowed_clients WHERE client_ip = ?', (client_ip,)).fetchone()

        if allowed:
            url = broadcast_config['broadcast_url'] if broadcast_config else ''
            conn.close()
            return jsonify({
                'success': True,
                'broadcast_url': url,
                'allowed': True
            })

        conn.close()
        return jsonify({
            'success': True,
            'broadcast_url': '',
            'allowed': False
        })

    except Exception as e:
        print(f"Error getting broadcast URL for client: {e}")
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/api/admin/status')
@login_required
def get_admin_status():
    """Get current system status for admin"""
    try:
        # Get current broadcast info from database
        conn = get_db_connection()
        broadcast_config = conn.execute('SELECT broadcast_url FROM broadcast_config WHERE id = 1').fetchone()
        settings = conn.execute('SELECT broadcast_all FROM broadcast_settings WHERE id = 1').fetchone()
        allowed_count = conn.execute('SELECT COUNT(*) as count FROM allowed_clients').fetchone()
        conn.close()

        # Count active clients
        now = datetime.now()
        active_count = len([
            ip for ip, info in active_servers.items()
            if now - info["last_seen"] < timedelta(seconds=60)
        ])

        status = {
            'success': True,
            'server_reachable': True,  # Since this is the same server
            'current_broadcast_url': broadcast_config['broadcast_url'] if broadcast_config else '',
            'broadcast_all': settings['broadcast_all'] if settings else False,
            'allowed_clients_count': allowed_count['count'] if allowed_count else 0,
            'active_clients_count': active_count,
            'timestamp': datetime.now().isoformat()
        }

        return jsonify(status)

    except Exception as e:
        return jsonify({
            'success': False,
            'message': f'Status check failed: {str(e)}'
        }), 500

# Initialize database when app starts
init_database()

if __name__ == '__main__':
    print("="*60)
    print("UNIFIED DIGITAL BROADCAST SYSTEM")
    print("="*60)
    print("🚀 Starting unified Flask server...")
    print(f"📊 Web Dashboard: http://localhost:5000")
    print(f"🔐 Login: admin / Admin#4545")
    print(f"📁 Default URL: \\10.133.115.50\Soft & Data folder\PRD DISPLAY BROADCAST\res\training-video-english.html")
    print(f"💓 Heartbeat endpoint: /heartbeat")
    print(f"📡 Client broadcast endpoint: /api/client/broadcast-url")
    print(f"💾 Database: SQLite (broadcast_system.db)")
    print("="*60)
    print("✅ All functionality merged into single server!")
    print("🔧 No need to run multiple servers")
    print("📱 Web interface and heartbeat on same port")
    print("🎯 URL persists when stopping broadcasts")
    print("="*60)
    print("Press Ctrl+C to stop the server")
    print("="*60)

    # Run the unified Flask app on port 5000 (same as original)
    app.run(host='0.0.0.0', port=5000, debug=True)
