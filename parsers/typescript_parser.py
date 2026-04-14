"""
TypeScript AST Parser using tree-sitter

This module provides TypeScript code parsing and analysis using tree-sitter.
"""

from tree_sitter import Language, Parser
import tree_sitter_typescript as tstypescript


class TypeScriptParser:
    """Parser for TypeScript source code using tree-sitter."""
    
    def __init__(self):
        """Initialize the TypeScript parser."""
        self.parser = Parser(Language(tstypescript.language_typescript()))
    
    def parse(self, source_code: str) -> any:
        """
        Parse TypeScript source code and return the AST.
        
        Args:
            source_code: TypeScript source code as string
            
        Returns:
            tree-sitter Tree object
        """
        if isinstance(source_code, str):
            source_code = source_code.encode('utf-8')
        return self.parser.parse(source_code)
    
    def parse_file(self, filepath: str) -> any:
        """
        Parse a TypeScript file and return the AST.
        
        Args:
            filepath: Path to TypeScript file
            
        Returns:
            tree-sitter Tree object
        """
        with open(filepath, 'rb') as f:
            source_code = f.read()
        return self.parser.parse(source_code)
    
    def get_symbols(self, tree: any) -> list:
        """
        Extract symbols (functions, classes, interfaces, variables) from parsed tree.
        
        Args:
            tree: Parsed tree-sitter tree
            
        Returns:
            List of symbol dictionaries with name, type, and location
        """
        symbols = []
        root_node = tree.root_node
        
        def traverse(node):
            # Function declarations
            if node.type == 'function_declaration':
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
            
            # Arrow functions assigned to variables (const/let/var x = () => ...)
            elif node.type == 'variable_declarator':
                name_node = node.child_by_field_name('name')
                value_node = node.child_by_field_name('value')
                if name_node and value_node and value_node.type == 'arrow_function':
                    symbols.append({
                        'name': name_node.text.decode('utf-8'),
                        'type': 'function',
                        'start_line': node.start_point[0],
                        'end_line': node.end_point[0],
                        'start_col': node.start_point[1],
                        'end_col': node.end_point[1],
                    })
            
            # Class declarations
            elif node.type == 'class_declaration':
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
            
            # Interface declarations
            elif node.type == 'interface_declaration':
                name_node = node.child_by_field_name('name')
                if name_node:
                    symbols.append({
                        'name': name_node.text.decode('utf-8'),
                        'type': 'interface',
                        'start_line': node.start_point[0],
                        'end_line': node.end_point[0],
                        'start_col': node.start_point[1],
                        'end_col': node.end_point[1],
                    })
            
            # Type aliases
            elif node.type == 'type_alias_declaration':
                name_node = node.child_by_field_name('name')
                if name_node:
                    symbols.append({
                        'name': name_node.text.decode('utf-8'),
                        'type': 'type',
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
                source_node = node.child_by_field_name('source')
                source = source_node.text.decode('utf-8').strip('"\'') if source_node else ''
                
                # Get imported names
                for child in node.children:
                    if child.type == 'import_clause':
                        for spec in child.children:
                            if spec.type == 'identifier':
                                imports.append({
                                    'type': 'import',
                                    'module': source,
                                    'name': spec.text.decode('utf-8'),
                                    'line': node.start_point[0],
                                })
                            elif spec.type == 'named_imports':
                                for item in spec.children:
                                    if item.type == 'import_specifier':
                                        name_node = item.child_by_field_name('name')
                                        alias_node = item.child_by_field_name('alias')
                                        if name_node:
                                            imports.append({
                                                'type': 'import',
                                                'module': source,
                                                'name': name_node.text.decode('utf-8'),
                                                'alias': alias_node.text.decode('utf-8') if alias_node else None,
                                                'line': node.start_point[0],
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
            if node.type in ['if_statement', 'for_statement', 'for_in_statement',
                           'while_statement', 'switch_statement', 'case_clause',
                           'catch_clause', 'conditional_type']:
                complexity += 1

            # Boolean operators and ternary
            if node.type in ['&&', '||', 'ternary_expression']:
                complexity += 1

            # Sum up children
            for child in node.children:
                complexity += calculate_complexity(child)

            return complexity

        def traverse(node):
            if node.type in ['function_declaration', 'method_definition', 'arrow_function']:
                name_node = node.child_by_field_name('name')
                if name_node:
                    name = name_node.text.decode('utf-8')
                    complexities[name] = 1 + calculate_complexity(node)
            
            for child in node.children:
                traverse(child)
        
        traverse(root_node)
        return complexities