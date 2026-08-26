# AST Parsing Guide

This document explains how workstream-fdd uses Abstract Syntax Tree (AST) parsing for dependency analysis.

## Why AST?

**Problem:** String-based pattern matching (grep, regex) is fragile and misses semantic relationships.

**Solution:** Parse source code into AST to get accurate structure:
- Function definitions and their bodies
- Class hierarchies
- Import/require statements
- Function calls (who calls whom)
- Control flow (branches, loops)
- Complexity metrics (cyclomatic complexity)

## Tree-Sitter: Multi-Language Parser

**Library:** [tree-sitter](https://tree-sitter.github.io/tree-sitter/)

**Why Tree-Sitter:**
- Supports 50+ languages (Python, JS, Go, Rust, Java, C++, etc.)
- Incremental parsing (fast)
- Error-tolerant (works on incomplete code)
- Unified query API across all languages

**Installation:**
```bash
pip install tree-sitter tree-sitter-python tree-sitter-javascript
# Or: npm install tree-sitter tree-sitter-python
```

## Parsing Workflow

### 1. Detect Language

```python
LANGUAGE_EXTENSIONS = {
    '.py': 'python',
    '.js': 'javascript',
    '.ts': 'typescript',
    '.go': 'go',
    '.rs': 'rust',
    '.java': 'java',
    '.cpp': 'cpp',
    '.c': 'c'
}

def detect_language(file_path):
    ext = Path(file_path).suffix
    return LANGUAGE_EXTENSIONS.get(ext, 'unknown')
```

### 2. Parse File to AST

```python
from tree_sitter import Language, Parser

# Load language grammar
PY_LANGUAGE = Language('build/my-languages.so', 'python')

# Create parser
parser = Parser()
parser.set_language(PY_LANGUAGE)

# Parse file
with open('src/auth.py', 'rb') as f:
    tree = parser.parse(f.read())

root_node = tree.root_node
```

### 3. Extract Nodes via Queries

**Tree-Sitter Query Language** (S-expression syntax):

```scheme
; Extract all function definitions
(function_definition
  name: (identifier) @func_name
  parameters: (parameters) @params
  body: (block) @body)

; Extract all function calls
(call
  function: (identifier) @callee)

; Extract imports
(import_statement
  name: (dotted_name) @module)
```

**Python API:**
```python
query = PY_LANGUAGE.query("""
(function_definition
  name: (identifier) @func_name)
""")

captures = query.captures(root_node)
functions = [node.text.decode('utf8') for node, _ in captures]
```

### 4. Build Dependency Graph

**Nodes:** Functions, classes, modules
**Edges:** Import relationships + call relationships

```python
def build_graph(nodes, edges):
    graph = {
        'nodes': [],
        'edges': []
    }
    
    for node in nodes:
        graph['nodes'].append({
            'id': node['id'],
            'name': node['name'],
            'file': node['file'],
            'complexity': estimate_complexity(node),
            'is_entry_point': is_public_api(node)
        })
    
    for edge in edges:
        graph['edges'].append({
            'from': edge['caller'],
            'to': edge['callee'],
            'type': edge['relation']  # 'imports' or 'calls'
        })
    
    return graph
```

## Complexity Estimation

**Cyclomatic Complexity:** Count decision points in code

```python
def estimate_complexity(node):
    complexity = 1  # Base complexity
    
    # Count branches (if, elif, else)
    complexity += count_nodes(node, 'if_statement')
    complexity += count_nodes(node, 'elif_clause')
    
    # Count loops (for, while)
    complexity += count_nodes(node, 'for_statement')
    complexity += count_nodes(node, 'while_statement')
    
    # Count exception handlers
    complexity += count_nodes(node, 'except_clause')
    
    # Count logical operators (and, or)
    complexity += count_nodes(node, 'boolean_operator')
    
    return complexity
```

**Heuristic (if tree-sitter unavailable):**
```python
complexity = lines_of_code + (num_branches * 2) + (nesting_depth * 3)
```

## Dependency Types

### 1. Import Dependencies
```python
# Direct import
import auth  # Depends on auth module

# From import
from utils import validate  # Depends on utils.validate

# Alias import
import database as db  # Depends on database
```

**AST Query:**
```scheme
(import_statement
  name: (dotted_name) @module)
(import_from_statement
  module_name: (dotted_name) @module
  name: (dotted_name) @symbol)
```

### 2. Call Dependencies
```python
def process_user(user):
    validated = validate_user(user)  # Calls validate_user
    return save_to_db(validated)      # Calls save_to_db
```

**AST Query:**
```scheme
(call
  function: (identifier) @callee)
(call
  function: (attribute
    object: (identifier) @object
    attribute: (identifier) @method))
```

### 3. Inheritance Dependencies
```python
class UserService(BaseService):  # Depends on BaseService
    pass
```

**AST Query:**
```scheme
(class_definition
  name: (identifier) @class_name
  superclasses: (argument_list
    (identifier) @parent_class))
```

## Entry Point Detection

**Entry points** = public APIs that external code calls

**Heuristics:**
1. **Top-level functions** in module (not nested)
2. **Public methods** (not prefixed with `_` in Python)
3. **Exported symbols** (in `__all__`, `export` keywords)
4. **Main function** (`main()`, `if __name__ == '__main__'`)
5. **Decorators** (`@app.route`, `@api.endpoint`)

```python
def is_entry_point(node):
    # Top-level (not nested in another function/class)
    if node.parent.type != 'module':
        return False
    
    # Not private (Python convention)
    if node.name.startswith('_'):
        return False
    
    # Has public decorator
    decorators = get_decorators(node)
    if any(d in PUBLIC_DECORATORS for d in decorators):
        return True
    
    return False
```

## Language-Specific Adaptations

### Python
- Entry points: `__all__`, public functions, `@app.route`
- Imports: `import`, `from ... import`
- Complexity: Count `if`, `for`, `while`, `except`, `and`, `or`

### JavaScript/TypeScript
- Entry points: `export`, `module.exports`, default exports
- Imports: `import`, `require()`
- Complexity: Count `if`, `for`, `while`, `switch`, `catch`, `&&`, `||`

### Go
- Entry points: Capitalized functions (public in Go)
- Imports: `import "package"`
- Complexity: Count `if`, `for`, `switch`, `select`, `defer`

### Java
- Entry points: `public` methods, `main()`
- Imports: `import package.Class`
- Complexity: Count `if`, `for`, `while`, `switch`, `catch`, `&&`, `||`

## Mock Implementation (Fallback)

If tree-sitter unavailable, use regex-based extraction:

```python
def extract_functions_mock(content):
    # Python: def function_name(params):
    pattern = r'^def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\('
    matches = re.findall(pattern, content, re.MULTILINE)
    return matches

def extract_imports_mock(content):
    # Python: import module or from module import symbol
    pattern = r'^(?:import|from)\s+([a-zA-Z_][a-zA-Z0-9_.]*)'
    matches = re.findall(pattern, content, re.MULTILINE)
    return matches

def extract_calls_mock(content):
    # function_name(...) calls
    pattern = r'([a-zA-Z_][a-zA-Z0-9_]*)\s*\('
    matches = re.findall(pattern, content)
    return matches
```

**Limitations:**
- Misses nested functions
- Misses method calls (obj.method())
- Fragile to syntax variations
- No semantic understanding

**Use only as last resort.** Tree-sitter is vastly superior.

## Output Format

**Dependency Graph JSON:**
```json
{
  "language": "python",
  "files_analyzed": 5,
  "total_nodes": 42,
  "total_edges": 67,
  "max_depth": 8,
  "nodes": [
    {
      "id": "node_1",
      "type": "function",
      "name": "validate_user",
      "file": "src/auth.py",
      "line_start": 10,
      "line_end": 45,
      "complexity": 15,
      "is_entry_point": true
    }
  ],
  "edges": [
    {
      "from": "node_1",
      "to": "node_2",
      "type": "calls",
      "weight": 1.0
    }
  ]
}
```

## Best Practices

1. **Parse incrementally:** Only re-parse changed files
2. **Cache ASTs:** Store parsed trees for large codebases
3. **Handle errors:** Tree-sitter is error-tolerant, but validate output
4. **Detect language reliably:** Use file extensions + heuristics
5. **Weight edges:** Calls in loops have higher weight than single calls
6. **Prune noise:** Ignore standard library calls (unless relevant)
7. **Validate graph:** Check for cycles, orphan nodes, unreachable code

## References

- [Tree-Sitter Documentation](https://tree-sitter.github.io/tree-sitter/)
- [Tree-Sitter Query Syntax](https://tree-sitter.github.io/tree-sitter/using-parsers#pattern-matching-with-queries)
- [Cyclomatic Complexity](https://en.wikipedia.org/wiki/Cyclomatic_complexity)
- [Python AST Module](https://docs.python.org/3/library/ast.html) (alternative for Python-only projects)
