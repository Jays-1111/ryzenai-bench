#!/usr/bin/env python3
"""
Local API Proxy Server
Bypass browser CORS restrictions for MiniMax, DeepSeek, etc.
"""

import http.server
import json
import urllib.request
import urllib.error
import ssl
import sys
import io

PORT = 8888

# API endpoint configuration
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
    """HTTP handler for proxy requests"""
    
    def do_OPTIONS(self):
        """Handle CORS preflight"""
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type, Authorization, X-API-Endpoint, X-API-Key, X-Model')
        self.end_headers()
    
    def do_POST(self):
        """Handle POST request - proxy to third-party API"""
        try:
            content_length = int(self.headers.get('Content-Length', 0))
            body = self.rfile.read(content_length).decode('utf-8')
            request_data = json.loads(body) if body else {}
            
            endpoint_name = self.headers.get('X-API-Endpoint', 'minimax')
            api_key = self.headers.get('X-API-Key', '')
            model = self.headers.get('X-Model', '')
            
            print(f"\n[Proxy] Endpoint: {endpoint_name}, Model: {model}")
            
            if not api_key:
                self.send_error_response(400, 'Missing X-API-Key header')
                return
            
            endpoint = API_ENDPOINTS.get(endpoint_name)
            if not endpoint:
                self.send_error_response(400, f'Unknown endpoint: {endpoint_name}')
                return
            
            # Build request body (OpenAI compatible format)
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
            
            print(f"[Proxy] Calling API: {api_url}")
            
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
                    print(f"[Proxy] Response received, length: {len(response_data)}")
                    self.send_success_response(response_json)
                    
            except urllib.error.HTTPError as e:
                error_body = e.read().decode('utf-8')
                print(f"[Proxy] API Error: {e.code}")
                self.send_error_response(e.code, f'API Error: {error_body[:500]}')
                
            except urllib.error.URLError as e:
                print(f"[Proxy] Network Error: {e.reason}")
                self.send_error_response(500, f'Network Error: {str(e.reason)}')
                
        except json.JSONDecodeError as e:
            self.send_error_response(400, f'Invalid JSON: {str(e)}')
        except Exception as e:
            print(f"[Proxy] Exception: {str(e)}")
            self.send_error_response(500, f'Server Error: {str(e)}')
    
    def send_success_response(self, data):
        """Send success response"""
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps(data, ensure_ascii=False).encode('utf-8'))
    
    def send_error_response(self, code, message):
        """Send error response"""
        self.send_response(code)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(json.dumps({'error': message}, ensure_ascii=False).encode('utf-8'))
    
    def log_message(self, format, *args):
        """Custom log format"""
        print(f"[{self.log_date_time_string()}] {args[0]}")


def main():
    """Start proxy server"""
    print("=" * 60)
    print("  LLM API Local Proxy Server")
    print("=" * 60)
    print(f"\nPort: {PORT}")
    print(f"Proxy URL: http://localhost:{PORT}")
    print("\nSupported endpoints:")
    for name in API_ENDPOINTS.keys():
        print(f"  - {name}")
    print("\nUsage:")
    print("  1. Keep this script running")
    print("  2. Open http://localhost:8080 in browser")
    print("  3. Select API endpoint and enter API Key")
    print("  4. Send a message to test")
    print("\nPress Ctrl+C to stop")
    print("-" * 60)
    
    server = http.server.HTTPServer(('0.0.0.0', PORT), ProxyHandler)
    print(f"\nServer started at http://localhost:{PORT}")
    
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\nServer stopped")
        server.shutdown()


if __name__ == '__main__':
    main()
