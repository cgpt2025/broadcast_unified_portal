# Unified setup.py - Works with single server on port 5000
import os, time, requests, socket, datetime, subprocess, psutil, ctypes

# Configuration - Single server URLs (both on same port)
SERVER_BASE_URL = "http://10.133.115.64:5000"
HEARTBEAT_URL = f"{SERVER_BASE_URL}/heartbeat"
BROADCAST_URL = f"{SERVER_BASE_URL}/api/client/broadcast-url"

# Browser configuration
BROWSER_PATH = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

def get_ip():
    """Get the local IP address and hostname"""
    ip = ""
    hostname = socket.gethostname()
    try:
        for iface_info in socket.getaddrinfo(hostname, None):
            ip = iface_info[4][0]
            if not ip.startswith("127.") and ":" not in ip:
                return ip, hostname
    except Exception as e:
        print(f"Error getting IP: {e}")
    return "Unknown", hostname

def is_process_running(process_name):
    """Check if a process is running"""
    for proc in psutil.process_iter(['name']):
        try:
            if proc.info['name'] and process_name.lower() in proc.info['name'].lower():
                return True
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return False

def kill_process(process_name):
    """Kill all instances of a process"""
    killed_count = 0
    for proc in psutil.process_iter(['pid', 'name']):
        try:
            if proc.info['name'] and process_name.lower() in proc.info['name'].lower():
                proc.kill()
                killed_count += 1
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    if killed_count > 0:
        print(f"Killed {killed_count} instances of {process_name}")

def get_broadcast_info():
    """Get broadcast information from the unified server"""
    try:
        response = requests.get(BROADCAST_URL, timeout=5)
        if response.status_code == 200:
            data = response.json()
            if data.get('success'):
                return {
                    'allowed': data.get('allowed', False),
                    'broadcast_url': data.get('broadcast_url', ''),
                    'error': None
                }
            else:
                return {
                    'allowed': False,
                    'broadcast_url': '',
                    'error': data.get('message', 'Unknown error')
                }
        else:
            return {
                'allowed': False,
                'broadcast_url': '',
                'error': f"Server returned status code: {response.status_code}"
            }
    except Exception as e:
        return {
            'allowed': False,
            'broadcast_url': '',
            'error': f"Failed to connect to server: {str(e)}"
        }

def open_browser_kiosk(url):
    """Open browser in kiosk mode with the specified URL"""
    try:
        print(f"Launching browser with URL: {url}")
        subprocess.Popen([BROWSER_PATH, "--kiosk", url], shell=True)
        return True
    except Exception as e:
        print(f"Error launching browser: {e}")
        return False

def bring_edge_to_front():
    """Bring Microsoft Edge window to the front"""
    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)

        def enum_windows_callback(hwnd, lParam):
            length = user32.GetWindowTextLengthW(hwnd)
            if length > 0 and user32.IsWindowVisible(hwnd):
                buff = ctypes.create_unicode_buffer(length + 1)
                user32.GetWindowTextW(hwnd, buff, length + 1)
                if "Microsoft Edge" in buff.value:
                    user32.ShowWindow(hwnd, 3)  # SW_SHOWMAXIMIZED
                    user32.SetForegroundWindow(hwnd)
                    return False  # Stop enumeration
            return True

        EnumWindowsProc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        user32.EnumWindows(EnumWindowsProc(enum_windows_callback), 0)
    except Exception as e:
        print(f"Error bringing Edge to front: {e}")

def send_heartbeat(ip, hostname):
    """Send heartbeat to the unified server"""
    try:
        response = requests.post(HEARTBEAT_URL, 
                               json={"ip": ip, "hostname": hostname}, 
                               timeout=5)
        if response.status_code == 200:
            result = response.json()
            print(f"✅ Heartbeat sent from {hostname}-{ip}. Status: {result.get('status', 'unknown')}")
            return True
        else:
            print(f"❌ Heartbeat failed with status code: {response.status_code}")
            return False
    except Exception as e:
        print(f"❌ Failed to send heartbeat: {e}")
        return False

def main_loop():
    """Main application loop"""
    ip, hostname = get_ip()
    last_heartbeat = 0
    last_broadcast_check = 0
    current_broadcast_url = ""
    browser_running = False

    print("🚀 Starting broadcast client...")
    print(f"📍 Client: {hostname} ({ip})")
    print(f"🖥️  Server: {SERVER_BASE_URL}")
    print(f"💓 Heartbeat: {HEARTBEAT_URL}")
    print(f"📡 Broadcast: {BROADCAST_URL}")
    print("-" * 60)

    while True:
        try:
            now = time.time()

            # Send heartbeat every 60 seconds
            if now - last_heartbeat >= 60:
                if send_heartbeat(ip, hostname):
                    print(f"📊 Server connection: OK")
                else:
                    print(f"⚠️  Server connection: FAILED")
                last_heartbeat = now

            # Check for broadcast updates every 5 seconds
            if now - last_broadcast_check >= 5:
                broadcast_info = get_broadcast_info()
                last_broadcast_check = now

                if broadcast_info['error']:
                    if 'connect' in broadcast_info['error'].lower():
                        print(f"⚠️  Server unreachable: {broadcast_info['error']}")
                    else:
                        print(f"❌ Broadcast check error: {broadcast_info['error']}")

                elif broadcast_info['allowed']:
                    new_url = broadcast_info['broadcast_url']

                    # If there's a new broadcast URL
                    if new_url and new_url != current_broadcast_url:
                        print(f"🎬 NEW BROADCAST: {new_url}")

                        # Kill existing browser if running
                        if browser_running:
                            print("🔄 Stopping previous broadcast...")
                            kill_process("msedge.exe")
                            time.sleep(2)

                        # Start new broadcast
                        if open_browser_kiosk(new_url):
                            time.sleep(3)  # Wait for browser to start
                            bring_edge_to_front()
                            current_broadcast_url = new_url
                            browser_running = True
                            print(f"✅ NOW BROADCASTING: {new_url}")
                        else:
                            print(f"❌ Failed to start browser for: {new_url}")

                    # If broadcast URL was cleared (stopped)
                    elif not new_url and current_broadcast_url:
                        print("🛑 BROADCAST STOPPED - Closing browser")
                        kill_process("msedge.exe")
                        current_broadcast_url = ""
                        browser_running = False

                else:
                    # Client is not allowed to receive broadcasts
                    if browser_running:
                        print("🚫 CLIENT NO LONGER ALLOWED - Stopping broadcast")
                        kill_process("msedge.exe")
                        current_broadcast_url = ""
                        browser_running = False
                    elif current_broadcast_url:
                        print("⏹️  No active broadcast")
                        current_broadcast_url = ""

            # Small delay to prevent excessive CPU usage
            time.sleep(0.5)

        except KeyboardInterrupt:
            print("\n🔴 Shutting down broadcast client...")
            if browser_running:
                print("🔄 Closing browser...")
                kill_process("msedge.exe")
            print("✅ Client stopped.")
            break
        except Exception as e:
            print(f"💥 Unexpected error in main loop: {e}")
            time.sleep(5)  # Wait before retrying

def test_server_connection():
    """Test connection to the unified server"""
    print("🔍 Testing server connection...")

    try:
        # Test heartbeat endpoint
        ip, hostname = get_ip()
        response = requests.post(HEARTBEAT_URL, 
                               json={"ip": ip, "hostname": hostname}, 
                               timeout=10)
        if response.status_code == 200:
            print("✅ Heartbeat endpoint: OK")
        else:
            print(f"❌ Heartbeat endpoint: Failed ({response.status_code})")

        # Test broadcast endpoint
        response = requests.get(BROADCAST_URL, timeout=10)
        if response.status_code == 200:
            print("✅ Broadcast endpoint: OK")
        else:
            print(f"❌ Broadcast endpoint: Failed ({response.status_code})")

        print("✅ Server connection test completed")
        return True

    except Exception as e:
        print(f"❌ Server connection test failed: {e}")
        print("⚠️  Make sure the unified server is running on the server machine")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("🚀 DIGITAL BROADCAST CLIENT - UNIFIED MODE")
    print("=" * 60)

    # Test server connection first
    if not test_server_connection():
        print("❌ Cannot connect to server. Exiting...")
        input("Press Enter to exit...")
        exit(1)

    # Clean start - close any existing Edge processes
    print("🧹 Cleaning up existing browser instances...")
    kill_process("msedge.exe")

    # Open Edge apps page briefly (as in original setup.py)
    try:
        print("🧪 Testing browser launch...")
        subprocess.Popen([BROWSER_PATH, "--app=edge://apps/"], shell=True)
        time.sleep(2)
        kill_process("msedge.exe")
        print("✅ Browser test completed")
    except Exception as e:
        print(f"⚠️  Browser test failed: {e}")

    print("=" * 60)
    print("🎯 Starting main broadcast client loop...")
    print("=" * 60)

    # Start the main loop
    main_loop()
