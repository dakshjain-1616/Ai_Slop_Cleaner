"""
Python AST Parser using tree-sitter

This module provides Python code parsing and analysis using tree-sitter.
"""

from tree_sitter import Language, Parser
import tree_sitter_python as tspython


class PythonParser:
    """Parser for Python source code using tree-sitter."""
    
    def __init__(self):
        """Initialize the Python parser."""
        self.parser = Parser(Language(tspython.language()))
    
    def parse(self, source_code: str) -> any:
        """
        Parse Python source code and return the AST.
        
        Args:
            source_code: Python source code as string
            
        Returns:
            tree-sitter Tree object
        """
        if isinstance(source_code, str):
            source_code = source_code.encode('utf-8')
        return self.parser.parse(source_code)
    
    def parse_file(self, filepath: str) -> any:
        """
        Parse a Python file and return the AST.
        
        Args:
            filepath: Path to Python file
            
        Returns:
            tree-sitter Tree object
        """
        with open(filepath, 'rb') as f:
            source_code = f.read()
        return self.parser.parse(source_code)
    
    def get_symbols(self, tree: any) -> list:
        """
        Extract symbols (functions, classes, variables) from parsed tree.
        
        Args:
            tree: Parsed tree-sitter tree
            
        Returns:
            List of symbol dictionaries with name, type, and location
        """
        symbols = []
        root_node = tree.root_node
        
        def traverse(node):
            # Function definitions
            if node.type == 'function_definition':
                name_node = node.child_by_field_name('name')
                if name_node:
                    symbols.append({
                        'name': name_node.text.decode('utf-8'),
                        'type': 'function',
                        'start_line': node.start_point[0],
                        'end_line': node.end_point[0],
                        'start_col': node.start_point[1],
                        'end_col': node.end_point[1],
                    })
            
            # Class definitions
            elif node.type == 'class_definition':
                name_node = node.child_by_field_name('name')
                if name_node:
                    symbols.append({
                        'name': name_node.text.decode('utf-8'),
                        'type': 'class',
                        'start_line': node.start_point[0],
                        'end_line': node.end_point[0],
                        'start_col': node.start_point[1],
                        'end_col': node.end_point[1],
                    })
            
            # Traverse children
            for child in node.children:
                traverse(child)
        
        traverse(root_node)
        return symbols
    
    def get_imports(self, tree: any) -> list:
        """
        Extract import statements from parsed tree.
        
        Args:
            tree: Parsed tree-sitter tree
            
        Returns:
            List of import dictionaries
        """
        imports = []
        root_node = tree.root_node
        
        def traverse(node):
            # Import statements
            if node.type == 'import_statement':
                for child in node.children:
                    if child.type == 'dotted_name':
                        imports.append({
                            'type': 'import',
                            'module': child.text.decode('utf-8'),
                            'line': node.start_point[0],
                        })
                    elif child.type == 'aliased_import':
                        name_node = child.child_by_field_name('name')
                        alias_node = child.child_by_field_name('alias')
                        if name_node:
                            imports.append({
                                'type': 'import',
                                'module': name_node.text.decode('utf-8'),
                                'alias': alias_node.text.decode('utf-8') if alias_node else None,
                                'line': node.start_point[0],
                            })
            
            # From imports
            elif node.type == 'import_from_statement':
                module_node = node.child_by_field_name('module_name')
                module_name = module_node.text.decode('utf-8') if module_node else ''

                for child in node.children:
                    if child.type == 'dotted_name' and child != module_node:
                        imports.append({
                            'type': 'from',
                            'module': module_name,
                            'name': child.text.decode('utf-8'),
                            # Use the child's own line so multi-line imports
                            # (from X import (\n    A,\n    B,\n)) get the
                            # correct per-name line number for the cleaner.
                            'line': child.start_point[0],
                        })
                    elif child.type == 'aliased_import':
                        name_node = child.child_by_field_name('name')
                        alias_node = child.child_by_field_name('alias')
                        if name_node:
                            imports.append({
                                'type': 'from',
                                'module': module_name,
                                'name': name_node.text.decode('utf-8'),
                                'alias': alias_node.text.decode('utf-8') if alias_node else None,
                                'line': child.start_point[0],
                            })
            
            # Traverse children
            for child in node.children:
                traverse(child)
        
        traverse(root_node)
        return imports
    
    def get_complexity(self, tree: any) -> dict:
        """
        Calculate cyclomatic complexity for functions in the tree.
        
        Args:
            tree: Parsed tree-sitter tree
            
        Returns:
            Dictionary mapping function names to complexity scores
        """
        complexities = {}
        root_node = tree.root_node
        
        def calculate_complexity(node):
            complexity = 0

            # Count decision points
            if node.type in ['if_statement', 'for_statement', 'while_statement',
                           'with_statement', 'except_clause', 'elif_clause']:
                complexity += 1

            # Boolean operators
            if node.type in ['and', 'or']:
                complexity += 1

            # Sum up children
            for child in node.children:
                complexity += calculate_complexity(child)

            return complexity

        def traverse(node):
            if node.type == 'function_definition':
                name_node = node.child_by_field_name('name')
                if name_node:
                    name = name_node.text.decode('utf-8')
                    complexities[name] = 1 + calculate_complexity(node)
            
            for child in node.children:
                traverse(child)
        
        traverse(root_node)
        return complexities