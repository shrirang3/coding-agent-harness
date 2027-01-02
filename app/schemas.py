TOOLS = [
    {
                "type": "function",
                "function": {
                    "name": "Read",
                    "description": "Read and return the contents of a file.",
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "The path to the file to read."
                            }
                        },
                        "required": ["path"]
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "Write",
                    "description": "write content to a file.",
                    "parameters": {
                        "type":"object",
                        "required": ["path", "content"],
                        "properties": {
                            "path": {
                                "type": "string",
                                "description": "The path to the file to write."
                            },
                            "content": {
                                "type": "string",
                                "description": "The content to write to the file."
                            }
                        }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "bash",
                    "description": "Execute a shell command.",
                    "parameters": {
                        "type": "object",
                        "required": ["command"],
                        "properties": {
                            "command": {
                                "type": "string",
                                "description": "The shell command to execute."
                            }
                        }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "skill",
                    "description": "Load a skill's instructions into the conversation",
                    "parameters": {
                        "type":"object",
                        "required": ["name"],
                        "properties": {
                            "name": {
                                "type": "string",
                                "description": "The name of the skill to load."
                            },
                            "arguments": {
                                "type": "string",
                                "description": "Optional arguments to pass to the skill."
                            }
                        }
                    }
                }
            },
            {
                "type": "function",
                "function": {
                    "name": "Edit",
                    "description": "Replace text in a file. old_string must match exactly once.",
                    "parameters": {
                        "type": "object",
                        "required": ["path", "old_string", "new_string"],
                        "properties": {
                            "path": {"type": "string"},
                            "old_string": {"type": "string"},
                            "new_string": {"type": "string"},
                        },
                    },
                },
            },
            {
                "type": "function",
                "function": {
                    "name": "Remember",
                    "description": "Save a durable fact about this project for future runs, such as how to run the tests. Do not save secrets, guesses, or details that only matter to the current task.",
                    "parameters": {
                        "type": "object",
                        "required": ["fact"],
                        "properties": {"fact": {"type": "string", "description": "One short, self-contained fact."}},
                    },
                },
            },

            {
                "type": "function",
                "function": {
                    "name": "SearchDocs",
                    "description": "Search the project's documentation in docs/ and return the most relevant passages. Use it before answering questions about how the project works.",
                    "parameters": {
                        "type": "object",
                        "required": ["query"],
                        "properties": {"query": {"type": "string", "description": "What to look for, in a few words."}},
                    },
                },
            },
            {       "type": "function",
                    "function": {
                        "name": "Agent",
                        "description": "Give an independent task to a subagent with a clean history. It sees only the prompt, and only its final answer comes back. Call it several times in one turn to run tasks in parallel.",
                        "parameters": {
                            "type": "object",
                            "required": ["prompt"],
                            "properties": {
                                "prompt": {"type": "string", "description": "The full task, with every detail the subagent needs."},
                                "role": {"type": "string", "description": "Optional. A role from the list in the system message. It sets the subagent's instructions and tools."}
                                },
                        },
                    },
            },


            {
                    "type": "function",
                    "function": {
                        "name": "WebSearch",
                        "description": "Search the web. Use it for recent events, current versions or prices, and facts you are not sure about. Cite the URLs you use.",
                        "parameters": {
                            "type": "object",
                            "required": ["query"],
                            "properties": {"query": {"type": "string", "description": "What to search for, in a few words."}},
                        },
                    },
                },

                {
                    "type": "function",
                    "function": {
                        "name": "FetchPage",
                        "description": "Read the full text of one web page. Use it when a search result looks right but its snippet is not enough.",
                        "parameters": {
                            "type": "object",
                            "required": ["url"],
                            "properties": {"url": {"type": "string", "description": "The full URL, starting with https://."}},
                        },
                    },
                },
                {
                    "type": "function",
                    "function": {
                        "name": "ShareNote",
                        "description": "Share a finding with the other agents working on this task. Use it for facts that change their work, in one or two sentences.",
                        "parameters": {
                            "type": "object",
                            "required": ["note"],
                            "properties": {"note": {"type": "string", "description": "One short, self-contained finding."}},
                        },
                    },
                },
                {
                    "type": "function",
                    "function": {
                        "name": "ReadNotes",
                        "description": "Read the findings other agents have shared. Use it before you start a task and again before your final answer.",
                        "parameters": {"type": "object", "properties": {}},
                    },
                },


]

LSP_TOOLS = [
               {
                    "type": "function",
                    "function": {
                        "name": "LSP",
                        "description": "Code intelligence via a language server. goToDefinition: where a symbol is defined. findReferences: every location that references a symbol, including its declaration. Point at the symbol with filePath and 1-based line and character.",
                        "parameters": {
                            "type": "object",
                            "properties": {
                                "operation": {"type": "string", "enum": ["goToDefinition", "findReferences"]},
                                "filePath": {
                                    "type": "string",
                                    "description": "Absolute path, or a path relative to the agent's current working directory."
                                },
                                "line": {"type": "integer", "minimum": 1, "description": "1-based line number of the symbol."},
                                "character": {"type": "integer", "minimum": 1, "description": "1-based character offset in UTF-16 code units (same as character count for ASCII)."}
                            },
                            "required": ["operation", "filePath", "line", "character"]
                        }
                    }
                }
]
