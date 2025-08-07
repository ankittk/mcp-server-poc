package main

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"net/http"
	"os"
	"strings"
	"time"

	"github.com/spf13/cobra"
)

type MCPRequest struct {
	JSONRPC string      `json:"jsonrpc"`
	ID      int         `json:"id"`
	Method  string      `json:"method"`
	Params  interface{} `json:"params"`
}

type MCPResponse struct {
	JSONRPC string      `json:"jsonrpc"`
	ID      int         `json:"id"`
	Result  interface{} `json:"result,omitempty"`
	Error   *MCPError   `json:"error,omitempty"`
}

type MCPError struct {
	Code    int    `json:"code"`
	Message string `json:"message"`
}

type Tool struct {
	Name        string                 `json:"name"`
	Description string                 `json:"description"`
	InputSchema map[string]interface{} `json:"inputSchema"`
}

type ToolCallParams struct {
	Name      string                 `json:"name"`
	Arguments map[string]interface{} `json:"arguments"`
}

var (
	serverURL string
	timeout   time.Duration
	requestID int = 1
)

func main() {
	runCLI()
}

func runCLI() {
	var rootCmd = &cobra.Command{
		Use:   "mcp-cli",
		Short: "MCP CLI tool for interacting with the Python MCP server",
		Long:  `A command-line interface for the Python MCP (Model Context Protocol) server.`,
	}

	rootCmd.PersistentFlags().StringVarP(&serverURL, "server", "s", "http://localhost:8081", "Python MCP Server URL")
	rootCmd.PersistentFlags().DurationVarP(&timeout, "timeout", "t", 30*time.Second, "Request timeout")

	// Tools command - list available tools
	var toolsCmd = &cobra.Command{
		Use:   "tools",
		Short: "List available tools from the MCP server",
		Run: func(cmd *cobra.Command, args []string) {
			listTools()
		},
	}

	// Call command - call a specific tool
	var callCmd = &cobra.Command{
		Use:   "call [tool_name]",
		Short: "Call a specific tool with arguments",
		Args:  cobra.MinimumNArgs(1),
		Run: func(cmd *cobra.Command, args []string) {
			toolName := args[0]
			// For now, we'll use default arguments
			// In a real implementation, you'd parse arguments from command line
			callTool(toolName, map[string]interface{}{})
		},
	}

	// File operations command
	var fileCmd = &cobra.Command{
		Use:   "file [operation] [path]",
		Short: "Perform file operations",
		Args:  cobra.ExactArgs(2),
		Run: func(cmd *cobra.Command, args []string) {
			operation := args[0]
			path := args[1]
			callTool("file_operations", map[string]interface{}{
				"operation": operation,
				"path":      path,
			})
		},
	}

	// Git operations command
	var gitCmd = &cobra.Command{
		Use:   "git [operation]",
		Short: "Perform Git operations",
		Args:  cobra.ExactArgs(1),
		Run: func(cmd *cobra.Command, args []string) {
			operation := args[0]
			callTool("git_operations", map[string]interface{}{
				"operation": operation,
			})
		},
	}

	// System info command
	var sysCmd = &cobra.Command{
		Use:   "sys [info_type]",
		Short: "Get system information",
		Args:  cobra.ExactArgs(1),
		Run: func(cmd *cobra.Command, args []string) {
			infoType := args[0]
			callTool("system_info", map[string]interface{}{
				"info_type": infoType,
			})
		},
	}

	// Code analysis command
	var codeCmd = &cobra.Command{
		Use:   "analyze [file_path]",
		Short: "Analyze code file",
		Args:  cobra.ExactArgs(1),
		Run: func(cmd *cobra.Command, args []string) {
			filePath := args[0]
			callTool("code_analysis", map[string]interface{}{
				"file_path": filePath,
			})
		},
	}

	// Chat command for interactive mode
	var chatCmd = &cobra.Command{
		Use:   "chat",
		Short: "Start an interactive chat session",
		Run: func(cmd *cobra.Command, args []string) {
			startChat()
		},
	}

	// Status command
	var statusCmd = &cobra.Command{
		Use:   "status",
		Short: "Check server status",
		Run: func(cmd *cobra.Command, args []string) {
			checkStatus()
		},
	}

	rootCmd.AddCommand(toolsCmd, callCmd, fileCmd, gitCmd, sysCmd, codeCmd, chatCmd, statusCmd)

	if err := rootCmd.Execute(); err != nil {
		fmt.Println(err)
		os.Exit(1)
	}
}

func sendMCPRequest(method string, params interface{}) (*MCPResponse, error) {
	requestID++
	req := MCPRequest{
		JSONRPC: "2.0",
		ID:      requestID,
		Method:  method,
		Params:  params,
	}

	jsonBody, err := json.Marshal(req)
	if err != nil {
		return nil, err
	}

	client := &http.Client{Timeout: timeout}
	resp, err := client.Post(serverURL+"/mcp", "application/json", bytes.NewBuffer(jsonBody))
	if err != nil {
		return nil, err
	}
	defer resp.Body.Close()

	if resp.StatusCode != http.StatusOK {
		body, _ := io.ReadAll(resp.Body)
		return nil, fmt.Errorf("server error: %s - %s", resp.Status, string(body))
	}

	var response MCPResponse
	if err := json.NewDecoder(resp.Body).Decode(&response); err != nil {
		return nil, err
	}

	return &response, nil
}

func listTools() {
	fmt.Println("Fetching available tools from Python MCP server...")

	response, err := sendMCPRequest("tools/list", map[string]interface{}{})
	if err != nil {
		fmt.Printf("Error: %v\n", err)
		return
	}

	if response.Error != nil {
		fmt.Printf("Server error: %s\n", response.Error.Message)
		return
	}

	if result, ok := response.Result.(map[string]interface{}); ok {
		if tools, ok := result["tools"].([]interface{}); ok {
			fmt.Printf("Available Tools (%d):\n\n", len(tools))
			for i, tool := range tools {
				if toolMap, ok := tool.(map[string]interface{}); ok {
					name := toolMap["name"].(string)
					description := toolMap["description"].(string)
					fmt.Printf("%d. %s\n   %s\n\n", i+1, name, description)
				}
			}
		}
	}
}

func callTool(toolName string, arguments map[string]interface{}) {
	fmt.Printf("Calling tool: %s\n", toolName)

	params := ToolCallParams{
		Name:      toolName,
		Arguments: arguments,
	}

	response, err := sendMCPRequest("tools/call", params)
	if err != nil {
		fmt.Printf("Error: %v\n", err)
		return
	}

	if response.Error != nil {
		fmt.Printf("Server error: %s\n", response.Error.Message)
		return
	}

	if result, ok := response.Result.(map[string]interface{}); ok {
		if content, ok := result["content"].([]interface{}); ok && len(content) > 0 {
			if firstContent, ok := content[0].(map[string]interface{}); ok {
				if text, ok := firstContent["text"].(string); ok {
					fmt.Printf("Result:\n%s\n", text)
					return
				}
			}
		}
	}

	fmt.Printf("Unexpected response format\n")
}

func startChat() {
	fmt.Println("MCP Agent Chat Session")
	fmt.Println("Type 'quit' or 'exit' to end the session")
	fmt.Println("Type 'help' for available commands")
	fmt.Println("Type 'tools' to see available tools")
	fmt.Println("---")

	// First, get available tools
	fmt.Println("Available tools:")
	listTools()
	fmt.Println("---")

	for {
		fmt.Print("You: ")
		var input string
		fmt.Scanln(&input)

		if input == "quit" || input == "exit" {
			fmt.Println("Goodbye!")
			break
		}

		if input == "help" {
			fmt.Println("Available commands:")
			fmt.Println("  - 'file read <path>' - Read a file")
			fmt.Println("  - 'file list <path>' - List directory contents")
			fmt.Println("  - 'git status' - Check Git status")
			fmt.Println("  - 'git log' - Show Git log")
			fmt.Println("  - 'sys all' - Get system information")
			fmt.Println("  - 'analyze <file>' - Analyze code file")
			fmt.Println("  - 'tools' - List available tools")
			fmt.Println("  - 'quit' or 'exit' - End session")
			fmt.Println("  - 'help' - Show this help")
			continue
		}

		if input == "tools" {
			listTools()
			continue
		}

		if input == "" {
			continue
		}

		// Simple command parsing
		words := strings.Fields(input)
		if len(words) >= 2 {
			switch words[0] {
			case "file":
				if len(words) >= 3 {
					callTool("file_operations", map[string]interface{}{
						"operation": words[1],
						"path":      words[2],
					})
				} else {
					fmt.Println("Usage: file <operation> <path>")
				}
			case "git":
				callTool("git_operations", map[string]interface{}{
					"operation": words[1],
				})
			case "sys":
				infoType := "all"
				if len(words) >= 2 {
					infoType = words[1]
				}
				callTool("system_info", map[string]interface{}{
					"info_type": infoType,
				})
			case "analyze":
				if len(words) >= 2 {
					callTool("code_analysis", map[string]interface{}{
						"file_path": words[1],
					})
				} else {
					fmt.Println("Usage: analyze <file_path>")
				}
			default:
				fmt.Printf("Unknown command: %s. Type 'help' for available commands.\n", words[0])
			}
		} else {
			fmt.Println("Please provide a command. Type 'help' for available commands.")
		}

		fmt.Println("---")
	}
}

func checkStatus() {
	client := &http.Client{Timeout: timeout}
	resp, err := client.Get(serverURL + "/health")
	if err != nil {
		fmt.Printf("Python MCP server is not reachable: %v\n", err)
		return
	}
	defer resp.Body.Close()

	if resp.StatusCode == http.StatusOK {
		fmt.Printf("Python MCP server is running at %s\n", serverURL)
	} else {
		fmt.Printf("Python MCP server responded with status: %s\n", resp.Status)
	}
}
