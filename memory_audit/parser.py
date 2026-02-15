"""
Memory Parser - Parse MEMORY.md and daily files into structured data
"""

import os
import re
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from datetime import datetime


@dataclass
class MemoryNode:
    """Represents a single memory node (topic, decision, contact, etc.)"""
    id: str
    type: str  # 'topic', 'decision', 'contact', 'skill', 'key_value'
    title: str
    content: str
    file_path: str
    line_number: int
    references: List[str]  # IDs of referenced nodes
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None


@dataclass
class MemoryGraph:
    """Graph structure of memory nodes"""
    nodes: Dict[str, MemoryNode]
    edges: List[Tuple[str, str, str]]  # (source_id, target_id, relationship_type)


class MemoryParser:
    """Parse markdown memory files into structured graph"""

    def __init__(self, workspace_path: str):
        self.workspace = Path(workspace_path)
        self.memory_file = self.workspace / "MEMORY.md"
        self.memory_dir = self.workspace / "memory"

    def parse_all(self) -> MemoryGraph:
        """Parse all memory files and build graph"""
        nodes = {}
        edges = []

        # Parse MEMORY.md (long-term memory)
        if self.memory_file.exists():
            file_nodes, file_edges = self._parse_memory_file(self.memory_file)
            nodes.update(file_nodes)
            edges.extend(file_edges)

        # Parse daily files
        if self.memory_dir.exists():
            for daily_file in sorted(self.memory_dir.glob("*.md")):
                file_nodes, file_edges = self._parse_memory_file(daily_file)
                nodes.update(file_nodes)
                edges.extend(file_edges)

        return MemoryGraph(nodes=nodes, edges=edges)

    def _parse_memory_file(self, file_path: Path) -> Tuple[Dict[str, MemoryNode], List[Tuple[str, str, str]]]:
        """Parse a single memory file"""
        nodes = {}
        edges = []

        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
            lines = content.split('\n')

        # Extract sections
        current_section = None
        current_content = []

        for i, line in enumerate(lines, 1):
            # Detect headers
            if line.startswith('##'):
                # Save previous section
                if current_section and current_content:
                    node = self._create_node(
                        current_section,
                        '\n'.join(current_content),
                        str(file_path),
                        i - len(current_content)
                    )
                    if node:
                        nodes[node.id] = node
                        # Extract references from content
                        refs = self._extract_references('\n'.join(current_content))
                        for ref in refs:
                            edges.append((node.id, ref, 'references'))

                current_section = line.strip('#').strip()
                current_content = []
            else:
                current_content.append(line)

        # Save last section
        if current_section and current_content:
            node = self._create_node(
                current_section,
                '\n'.join(current_content),
                str(file_path),
                len(lines) - len(current_content)
            )
            if node:
                nodes[node.id] = node

        return nodes, edges

    def _create_node(self, title: str, content: str, file_path: str, line_number: int) -> Optional[MemoryNode]:
        """Create a memory node from section"""
        if not title or not content.strip():
            return None

        # Determine node type
        node_type = self._classify_section(title)

        # Generate unique ID
        node_id = self._generate_id(title, file_path)

        return MemoryNode(
            id=node_id,
            type=node_type,
            title=title,
            content=content.strip(),
            file_path=file_path,
            line_number=line_number,
            references=[]
        )

    def _classify_section(self, title: str) -> str:
        """Classify section type based on title"""
        title_lower = title.lower()

        if 'contact' in title_lower or 'community' in title_lower:
            return 'contact'
        elif 'decision' in title_lower or 'key' in title_lower:
            return 'decision'
        elif 'skill' in title_lower or 'tool' in title_lower:
            return 'skill'
        elif 'config' in title_lower or 'token' in title_lower or 'api' in title_lower:
            return 'key_value'
        else:
            return 'topic'

    def _generate_id(self, title: str, file_path: str) -> str:
        """Generate unique ID for node"""
        # Simple: title + file hash
        file_hash = str(hash(file_path))[-4:]
        title_clean = re.sub(r'[^a-zA-Z0-9]', '_', title.lower())[:30]
        return f"{title_clean}_{file_hash}"

    def _extract_references(self, content: str) -> List[str]:
        """Extract references to other nodes from content"""
        refs = []

        # Extract markdown links [text](path)
        md_links = re.findall(r'\[([^\]]+)\]\(([^\)]+)\)', content)
        for text, path in md_links:
            refs.append(path)

        # Extract @mentions
        mentions = re.findall(r'@([a-zA-Z0-9_-]+)', content)
        refs.extend(mentions)

        return refs


if __name__ == "__main__":
    # Test parser
    parser = MemoryParser("C:\\Users\\azasc\\.openclaw\\workspace")
    graph = parser.parse_all()

    print(f"Parsed {len(graph.nodes)} nodes")
    print(f"Found {len(graph.edges)} edges")

    # Print sample nodes
    for node_id, node in list(graph.nodes.items())[:5]:
        print(f"\n[{node.type}] {node.title}")
        print(f"  File: {node.file_path}:{node.line_number}")
        print(f"  Content: {node.content[:100]}...")
