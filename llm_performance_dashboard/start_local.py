#!/usr/bin/env python3
"""
LLM Dashboard Local Server
- Serves static files (HTML/CSS/JS) on port 8080
- Proxies API requests on port 8888
"""

import http.server
import socketserver
import json
import urllib.request
import urllib.error
import ssl
import threading
import os
import sys
import socket

# Configuration
STATIC_PORT = 8080
PROXY_PORT = 8888
STATIC_DIR = os.path.dirname(os.path.abspath(__file__))


def get_local_ip():
    """Get local IP address for LAN access"""
    try:
        # Create a socket to get local IP
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
        s.close()
        return local_ip
    except Exception:
        return "127.0.0.1"

# API endpoints
API_ENDPOINTS = {
    'minimax': {
        'url': 'https://api.minimaxi.com/v1/chat/completions',
        'format': 'openai'
    },
    'deepseek': {
        'url': 'https://api.deepseek.com/v1/chat/completions',
        'format': 'openai'
    },
    'zhipu': {
        'url': 'https://open.bigmodel.cn/api/paas/v4/chat/completions',
        'format': 'openai'
    },
    'moonshot': {
        'url': 'https://api.moonshot.cn/v1/chat/completions',
        'format': 'openai'
    },
    'qwen': {
        'url': 'https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions',
        'format': 'openai'
    },
    'siliconflow': {
        'url': 'https://api.siliconflow.cn/v1/chat/completions',
        'format': 'openai'
    },
    'openai': {
        'url': 'https://api.openai.com/v1/chat/completions',
        'format': 'openai'
    }
}


class ProxyHandler(http.server.BaseHTTPRequestHandler):
    """API Proxy Handler"""
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-API-Endpoint, X-API-Key, X-Model')
        self.end_headers()
    
    def do_POST(self):
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length).decode('utf-8')
            request_data = json.loads(body) if body else {}
            
            endpoint_name = self.headers.get('X-API-Endpoint', 'minimax')
            api_key = self.headers.get('X-API-Key', '')
            model = self.headers.get('X-Model', '')
            
            print(f"[Proxy] Endpoint: {endpoint_name}, Model: {model}")
            
            if not api_key:
                self.send_error_response(400, 'Missing API Key')
                return
            
            endpoint = API_ENDPOINTS.get(endpoint_name)
            if not endpoint:
                self.send_error_response(400, f'Unknown endpoint: {endpoint_name}')
                return
            
            api_body = {
                'model': model or 'MiniMax-M2.5',
                'messages': request_data.get('messages', []),
                'max_tokens': request_data.get('max_tokens', 2000),
                'temperature': request_data.get('temperature', 0.3)
            }
            
            api_url = endpoint['url']
            headers = {
                'Content-Type': 'application/json',
                'Authorization': f'Bearer {api_key}'
            }
            
            print(f"[Proxy] Calling: {api_url}")
            
            req = urllib.request.Request(
                api_url,
                data=json.dumps(api_body).encode('utf-8'),
                headers=headers,
                method='POST'
            )
            
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            
            try:
                with urllib.request.urlopen(req, context=context, timeout=120) as response:
                    response_data = response.read().decode('utf-8')
                    response_json = json.loads(response_data)
                    print(f"[Proxy] Response OK, length: {len(response_data)}")
                    self.send_success_response(response_json)
                    
            except urllib.error.HTTPError as e:
                error_body = e.read().decode('utf-8')
                print(f"[Proxy] API Error {e.code}: {error_body[:200]}")
                self.send_error_response(e.code, f'API Error: {error_body[:500]}')
                
            except urllib.error.URLError as e:
                print(f"[Proxy] Network Error: {e.reason}")
                self.send_error_response(500, f'Network Error: {str(e.reason)}')
                
        except Exception as e:
            print(f"[Proxy] Exception: {str(e)}")
            self.send_error_response(500, f'Server Error: {str(e)}')
    
    def send_success_response(self, data):
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
    
    def send_error_response(self, code, message):
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps({'error': message}).encode('utf-8'))
    
    def log_message(self, format, *args):
        pass  # Quiet logging


class StaticHandler(http.server.SimpleHTTPRequestHandler):
    """Static file handler"""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=STATIC_DIR, **kwargs)
    
    def log_message(self, format, *args):
        pass  # Quiet logging


class ReusableTCPServer(socketserver.TCPServer):
    """TCPServer with SO_REUSEADDR option enabled"""
    allow_reuse_address = True


def is_port_in_use(port):
    """Check if a port is in use"""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        try:
            s.bind(('', port))
            return False
        except OSError:
            return True


def find_available_port(start_port, max_attempts=10):
    """Find an available port starting from start_port"""
    for i in range(max_attempts):
        port = start_port + i
        if not is_port_in_use(port):
            return port
    return None


def start_static_server(port):
    """Start static file server"""
    try:
        # Bind to 0.0.0.0 for LAN access
        with ReusableTCPServer(("0.0.0.0", port), StaticHandler) as httpd:
            local_ip = get_local_ip()
            print(f"[Static] Serving at http://localhost:{port}")
            print(f"[Static] LAN access: http://{local_ip}:{port}")
            httpd.serve_forever()
    except OSError as e:
        print(f"[Static] Error starting server on port {port}: {e}")
        import traceback
        traceback.print_exc()


def start_proxy_server(port):
    """Start API proxy server"""
    try:
        # Use TCPServer with 0.0.0.0 to support LAN access
        class ProxyTCPServer(socketserver.TCPServer):
            allow_reuse_address = True
            def server_bind(self):
                self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
                self.socket.bind(self.server_address)
        
        server = ProxyTCPServer(('0.0.0.0', port), ProxyHandler)
        local_ip = get_local_ip()
        print(f"[Proxy] Listening at http://localhost:{port}")
        print(f"[Proxy] LAN access: http://{local_ip}:{port}")
        server.serve_forever()
    except OSError as e:
        print(f"[Proxy] Error starting server on port {port}: {e}")
        import traceback
        traceback.print_exc()


def main():
    # Find available ports
    # 保持静态端口和代理端口的固定关系：proxy_port = static_port + 808
    # 这样前端可以通过 static_port 计算出 proxy_port
    static_port = find_available_port(STATIC_PORT)
    proxy_port = static_port + 808  # 8080 -> 8888, 8082 -> 8890
    
    # 如果计算出的代理端口被占用，尝试下一个
    while is_port_in_use(proxy_port):
        static_port = find_available_port(static_port + 1)
        if static_port is None:
            print(f"[Error] Cannot find available port pair for servers")
            sys.exit(1)
        proxy_port = static_port + 808
    
    if static_port is None:
        print(f"[Error] Cannot find available port for static server (tried {STATIC_PORT}-{STATIC_PORT+9})")
        sys.exit(1)
    
    if proxy_port is None:
        print(f"[Error] Cannot find available port for proxy server (tried {PROXY_PORT}-{PROXY_PORT+9})")
        sys.exit(1)
    
    if static_port != STATIC_PORT:
        print(f"[Note] Port {STATIC_PORT} is in use, using {static_port} instead")
    
    if proxy_port != PROXY_PORT:
        print(f"[Note] Port {PROXY_PORT} is in use, using {proxy_port} instead")
    
    # Get local IP for LAN access
    local_ip = get_local_ip()
    
    print("=" * 60)
    print("  LLM Dashboard Local Server")
    print("=" * 60)
    print(f"\n  本机访问:      http://localhost:{static_port}")
    print(f"  局域网访问:    http://{local_ip}:{static_port}")
    print(f"  API Proxy:     http://localhost:{proxy_port}")
    print("\n  Supported API endpoints:")
    for name in API_ENDPOINTS.keys():
        print(f"    - {name}")
    print("\n  其他设备可通过局域网地址访问")
    print("  Press Ctrl+C to stop")
    print("-" * 60)
    
    # Start both servers in threads
    static_thread = threading.Thread(target=start_static_server, args=(static_port,), daemon=True)
    proxy_thread = threading.Thread(target=start_proxy_server, args=(proxy_port,), daemon=True)
    
    static_thread.start()
    proxy_thread.start()
    
    print(f"\n  本机打开:   http://localhost:{static_port}")
    print(f"  局域网打开: http://{local_ip}:{static_port}\n")
    
    try:
        # Keep main thread alive
        while True:
            static_thread.join(1)
            proxy_thread.join(1)
    except KeyboardInterrupt:
        print("\n\n  Server stopped")
        sys.exit(0)


if __name__ == '__main__':
    main()
