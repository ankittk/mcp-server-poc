#!/usr/bin/env python3
"""
MCP (Model Context Protocol) Server for VS Code Integration
This server provides tools that can be used by AI assistants in VS Code
"""

import json
import sys
import os
import time
import subprocess
import requests
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass

@dataclass
class Tool:
    name: str
    description: str
    input_schema: Dict[str, Any]

class MCPServer:
    def __init__(self):
        self.tools = self._register_tools()
        self.connected_clients = set()
        
    def _register_tools(self) -> List[Tool]:
        """Register all available tools"""
        return [
            Tool(
                name="file_operations",
                description="Perform file operations like read, write, list, and search",
                input_schema={
                    "type": "object",
                    "properties": {
                        "operation": {
                            "type": "string",
                            "enum": ["read", "write", "list", "search", "delete"],
                            "description": "The file operation to perform"
                        },
                        "path": {
                            "type": "string",
                            "description": "File or directory path"
                        },
                        "content": {
                            "type": "string",
                            "description": "Content to write (for write operation)"
                        },
                        "pattern": {
                            "type": "string",
                            "description": "Search pattern (for search operation)"
                        }
                    },
                    "required": ["operation"]
                }
            ),
            Tool(
                name="code_analysis",
                description="Analyze code for quality, issues, and suggestions",
                input_schema={
                    "type": "object",
                    "properties": {
                        "file_path": {
                            "type": "string",
                            "description": "Path to the file to analyze"
                        },
                        "language": {
                            "type": "string",
                            "description": "Programming language"
                        },
                        "analysis_type": {
                            "type": "string",
                            "enum": ["quality", "security", "performance", "style"],
                            "description": "Type of analysis to perform"
                        }
                    }
                }
            ),
            Tool(
                name="git_operations",
                description="Perform Git operations like status, commit, push, pull",
                input_schema={
                    "type": "object",
                    "properties": {
                        "operation": {
                            "type": "string",
                            "enum": ["status", "commit", "push", "pull", "log", "diff"],
                            "description": "Git operation to perform"
                        },
                        "message": {
                            "type": "string",
                            "description": "Commit message (for commit operation)"
                        },
                        "files": {
                            "type": "array",
                            "items": {"type": "string"},
                            "description": "Files to include in operation"
                        }
                    },
                    "required": ["operation"]
                }
            ),
            Tool(
                name="system_info",
                description="Get system information like CPU, memory, disk usage",
                input_schema={
                    "type": "object",
                    "properties": {
                        "info_type": {
                            "type": "string",
                            "enum": ["cpu", "memory", "disk", "network", "all"],
                            "description": "Type of system information to retrieve"
                        }
                    }
                }
            ),
            Tool(
                name="web_search",
                description="Search the web for information",
                input_schema={
                    "type": "object",
                    "properties": {
                        "query": {
                            "type": "string",
                            "description": "Search query"
                        },
                        "max_results": {
                            "type": "integer",
                            "description": "Maximum number of results to return"
                        }
                    },
                    "required": ["query"]
                }
            )
        ]
    
    def handle_tools_list(self, request_id: int) -> Dict[str, Any]:
        """Handle tools/list request"""
        tools_data = []
        for tool in self.tools:
            tools_data.append({
                "name": tool.name,
                "description": tool.description,
                "inputSchema": tool.input_schema
            })
        
        return {
            "jsonrpc": "2.0",
            "id": request_id,
            "result": {
                "tools": tools_data
            }
        }
    
    def handle_tools_call(self, request_id: int, params: Dict[str, Any]) -> Dict[str, Any]:
        """Handle tools/call request"""
        try:
            tool_name = params.get("name")
            arguments = params.get("arguments", {})
            
            # Find the tool
            tool = next((t for t in self.tools if t.name == tool_name), None)
            if not tool:
                return {
                    "jsonrpc": "2.0",
                    "id": request_id,
                    "error": {
                        "code": -32601,
                        "message": f"Tool '{tool_name}' not found"
                    }
                }
            
            # Execute the tool
            result = self._execute_tool(tool_name, arguments)
            
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "result": {
                    "content": [
                        {
                            "type": "text",
                            "text": result
                        }
                    ]
                }
            }
            
        except Exception as e:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32603,
                    "message": f"Internal error: {str(e)}"
                }
            }
    
    def _execute_tool(self, tool_name: str, arguments: Dict[str, Any]) -> str:
        """Execute a specific tool"""
        if tool_name == "file_operations":
            return self._file_operations(arguments)
        elif tool_name == "code_analysis":
            return self._code_analysis(arguments)
        elif tool_name == "git_operations":
            return self._git_operations(arguments)
        elif tool_name == "system_info":
            return self._system_info(arguments)
        elif tool_name == "web_search":
            return self._web_search(arguments)
        else:
            return f"Unknown tool: {tool_name}"
    
    def _file_operations(self, args: Dict[str, Any]) -> str:
        """Handle file operations"""
        operation = args.get("operation")
        path = args.get("path", ".")
        
        try:
            if operation == "read":
                if os.path.isfile(path):
                    with open(path, 'r', encoding='utf-8') as f:
                        content = f.read()
                    return f"File content of {path}:\n\n{content[:1000]}{'...' if len(content) > 1000 else ''}"
                else:
                    return f"File not found: {path}"
            
            elif operation == "write":
                content = args.get("content", "")
                with open(path, 'w', encoding='utf-8') as f:
                    f.write(content)
                return f"Successfully wrote to {path}"
            
            elif operation == "list":
                if os.path.isdir(path):
                    files = os.listdir(path)
                    return f"Directory listing for {path}:\n" + "\n".join(f"  - {f}" for f in files[:20])
                else:
                    return f"Directory not found: {path}"
            
            elif operation == "search":
                pattern = args.get("pattern", "")
                if os.path.isdir(path):
                    matches = []
                    for root, dirs, files in os.walk(path):
                        for file in files:
                            if pattern.lower() in file.lower():
                                matches.append(os.path.join(root, file))
                    return f"Search results for '{pattern}' in {path}:\n" + "\n".join(f"  - {m}" for m in matches[:10])
                else:
                    return f"Directory not found: {path}"
            
            else:
                return f"Unknown file operation: {operation}"
                
        except Exception as e:
            return f"Error performing file operation: {str(e)}"
    
    def _code_analysis(self, args: Dict[str, Any]) -> str:
        """Handle code analysis"""
        file_path = args.get("file_path", "")
        language = args.get("language", "auto")
        analysis_type = args.get("analysis_type", "quality")
        
        if not file_path or not os.path.exists(file_path):
            return "File not found for analysis"
        
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            
            lines = content.split('\n')
            char_count = len(content)
            line_count = len(lines)
            
            analysis = f"Code Analysis for {file_path}\n"
            analysis += f"Language: {language}\n"
            analysis += f"Analysis Type: {analysis_type}\n"
            analysis += f"Lines of Code: {line_count}\n"
            analysis += f"Characters: {char_count}\n"
            
            if analysis_type == "quality":
                # Simple quality metrics
                empty_lines = sum(1 for line in lines if line.strip() == "")
                comment_lines = sum(1 for line in lines if line.strip().startswith('#'))
                
                analysis += f"Empty Lines: {empty_lines}\n"
                analysis += f"Comment Lines: {comment_lines}\n"
                analysis += f"Code Density: {((line_count - empty_lines - comment_lines) / line_count * 100):.1f}%\n"
            
            return analysis
            
        except Exception as e:
            return f"Error analyzing code: {str(e)}"
    
    def _git_operations(self, args: Dict[str, Any]) -> str:
        """Handle Git operations"""
        operation = args.get("operation")
        
        try:
            if operation == "status":
                result = subprocess.run(["git", "status", "--porcelain"], 
                                      capture_output=True, text=True, cwd=os.getcwd())
                if result.returncode == 0:
                    return f"Git Status:\n{result.stdout or 'Working directory clean'}"
                else:
                    return f"Git error: {result.stderr}"
            
            elif operation == "log":
                result = subprocess.run(["git", "log", "--oneline", "-5"], 
                                      capture_output=True, text=True, cwd=os.getcwd())
                if result.returncode == 0:
                    return f"Recent Git Log:\n{result.stdout}"
                else:
                    return f"Git error: {result.stderr}"
            
            elif operation == "diff":
                result = subprocess.run(["git", "diff"], 
                                      capture_output=True, text=True, cwd=os.getcwd())
                if result.returncode == 0:
                    return f"Git Diff:\n{result.stdout[:500]}{'...' if len(result.stdout) > 500 else ''}"
                else:
                    return f"Git error: {result.stderr}"
            
            else:
                return f"Git operation '{operation}' not implemented yet"
                
        except Exception as e:
            return f"Error performing Git operation: {str(e)}"
    
    def _system_info(self, args: Dict[str, Any]) -> str:
        """Handle system information requests"""
        info_type = args.get("info_type", "all")
        
        info = "System Information\n"
        
        if info_type in ["cpu", "all"]:
            try:
                with open('/proc/cpuinfo', 'r') as f:
                    cpu_info = f.read()
                cpu_count = cpu_info.count('processor')
                info += f"CPU Cores: {cpu_count}\n"
            except:
                info += "CPU Info: Not available\n"
        
        if info_type in ["memory", "all"]:
            try:
                with open('/proc/meminfo', 'r') as f:
                    mem_info = f.read()
                total_mem = int(mem_info.split('\n')[0].split()[1]) // 1024
                info += f"Total Memory: {total_mem} MB\n"
            except:
                info += "Memory Info: Not available\n"
        
        if info_type in ["disk", "all"]:
            try:
                result = subprocess.run(["df", "-h", "."], capture_output=True, text=True)
                if result.returncode == 0:
                    info += f"Disk Usage:\n{result.stdout}"
            except:
                info += "Disk Info: Not available\n"
        
        return info
    
    def _web_search(self, args: Dict[str, Any]) -> str:
        """Handle web search requests"""
        query = args.get("query", "")
        max_results = args.get("max_results", 3)
        
        if not query:
            return "No search query provided"
        
        # This is a mock implementation
        # In a real implementation, you would use a search API
        return f"Web Search Results for '{query}':\n\n" + \
               f"This would return up to {max_results} search results from the web.\n" + \
               f"To implement real web search, you would need to integrate with a search API like Google Custom Search or DuckDuckGo."
    
    def handle_request(self, request: Dict[str, Any]) -> Dict[str, Any]:
        """Handle incoming MCP requests"""
        method = request.get("method")
        request_id = request.get("id", 1)
        params = request.get("params", {})
        
        if method == "tools/list":
            return self.handle_tools_list(request_id)
        elif method == "tools/call":
            return self.handle_tools_call(request_id, params)
        else:
            return {
                "jsonrpc": "2.0",
                "id": request_id,
                "error": {
                    "code": -32601,
                    "message": f"Method '{method}' not found"
                }
            }

def main():
    """Main function to run the MCP server"""
    server = MCPServer()
    
    print("MCP Server starting...")
    print("Available tools:")
    for tool in server.tools:
        print(f"  - {tool.name}: {tool.description}")
    print("\nServer is ready to handle MCP requests!")
    
    # For now, we'll run a simple HTTP server
    # In a real implementation, you'd use WebSocket or stdio for MCP protocol
    from http.server import HTTPServer, BaseHTTPRequestHandler
    import json
    
    class MCPHandler(BaseHTTPRequestHandler):
        def do_POST(self):
            if self.path == '/mcp':
                content_length = int(self.headers['Content-Length'])
                post_data = self.rfile.read(content_length)
                
                try:
                    request = json.loads(post_data.decode('utf-8'))
                    response = server.handle_request(request)
                    
                    self.send_response(200)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    self.wfile.write(json.dumps(response).encode())
                    
                except Exception as e:
                    self.send_response(500)
                    self.send_header('Content-type', 'application/json')
                    self.end_headers()
                    error_response = {
                        "jsonrpc": "2.0",
                        "id": 1,
                        "error": {
                            "code": -32603,
                            "message": f"Internal error: {str(e)}"
                        }
                    }
                    self.wfile.write(json.dumps(error_response).encode())
            else:
                self.send_response(404)
                self.end_headers()
        
        def do_GET(self):
            if self.path == '/health':
                self.send_response(200)
                self.send_header('Content-type', 'application/json')
                self.end_headers()
                response = {"status": "healthy", "service": "python-mcp-server"}
                self.wfile.write(json.dumps(response).encode())
            else:
                self.send_response(404)
                self.end_headers()
    
    # Start the server
    port = 8081
    httpd = HTTPServer(('localhost', port), MCPHandler)
    print(f"MCP Server listening on http://localhost:{port}")
    print("Use '/mcp' endpoint for MCP protocol requests")
    print("Use '/health' endpoint for health checks")
    
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down MCP server...")
        httpd.shutdown()

if __name__ == "__main__":
    main() 