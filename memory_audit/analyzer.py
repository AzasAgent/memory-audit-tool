"""
Memory Analyzer - Detect gaps, orphans, and issues in memory graph
"""

from typing import List, Dict, Set
from dataclasses import dataclass
from .parser import MemoryGraph, MemoryNode


@dataclass
class AuditIssue:
    """Represents an issue found during audit"""
    severity: str  # 'critical', 'warning', 'info'
    node_id: str
    issue_type: str
    description: str
    recommendation: str


class MemoryAnalyzer:
    """Analyze memory graph for issues"""

    def __init__(self, graph: MemoryGraph):
        self.graph = graph

    def analyze(self) -> List[AuditIssue]:
        """Run all checks and return issues"""
        issues = []

        # Run checks
        issues.extend(self._check_orphans())
        issues.extend(self._check_broken_refs())
        issues.extend(self._check_stale_nodes())
        issues.extend(self._check_unconnected_nodes())

        return issues

    def _check_orphans(self) -> List[AuditIssue]:
        """Find nodes with no references (in or out)"""
        issues = []

        # Build reference sets
        referenced_nodes = set()
        referencing_nodes = set()

        for source, target, _ in self.graph.edges:
            referenced_nodes.add(target)
            referencing_nodes.add(source)

        for node_id, node in self.graph.nodes.items():
            if node_id not in referenced_nodes and node_id not in referencing_nodes:
                issues.append(AuditIssue(
                    severity='warning',
                    node_id=node_id,
                    issue_type='orphaned_node',
                    description=f"Node '{node.title}' has no references (in or out)",
                    recommendation="Consider linking this node to related content or pruning if obsolete"
                ))

        return issues

    def _check_broken_refs(self) -> List[AuditIssue]:
        """Find references to non-existent nodes"""
        issues = []
        node_ids = set(self.graph.nodes.keys())

        for source, target, rel_type in self.graph.edges:
            if target not in node_ids:
                issues.append(AuditIssue(
                    severity='critical',
                    node_id=source,
                    issue_type='broken_reference',
                    description=f"Node references non-existent target: {target}",
                    recommendation="Fix or remove the broken reference"
                ))

        return issues

    def _check_stale_nodes(self) -> List[AuditIssue]:
        """Find nodes that haven't been updated recently"""
        issues = []

        # For now, check if node has any date markers in content
        # (Full implementation would use file timestamps)
        for node_id, node in self.graph.nodes.items():
            if 'TODO' in node.content or 'OPEN' in node.content.upper():
                issues.append(AuditIssue(
                    severity='info',
                    node_id=node_id,
                    issue_type='unresolved_item',
                    description=f"Node '{node.title}' contains unresolved items",
                    recommendation="Review and resolve or update TODO items"
                ))

        return issues

    def _check_unconnected_nodes(self) -> List[AuditIssue]:
        """Find nodes in clusters that aren't connected to main graph"""
        issues = []

        # Build adjacency list
        adjacency = {node_id: set() for node_id in self.graph.nodes}

        for source, target, _ in self.graph.edges:
            if source in adjacency:
                adjacency[source].add(target)
            if target in adjacency:
                adjacency[target].add(source)

        # Find connected components (simplified)
        visited = set()
        components = []

        for node_id in self.graph.nodes:
            if node_id not in visited:
                component = self._dfs(node_id, adjacency, visited)
                components.append(component)

        # Flag small isolated components
        for component in components:
            if len(component) == 1:
                node = self.graph.nodes[list(component)[0]]
                issues.append(AuditIssue(
                    severity='info',
                    node_id=list(component)[0],
                    issue_type='isolated_node',
                    description=f"Node '{node.title}' is isolated (no connections)",
                    recommendation="Consider connecting to related topics or pruning"
                ))

        return issues

    def _dfs(self, start: str, adjacency: Dict[str, Set[str]], visited: Set[str]) -> Set[str]:
        """Depth-first search to find connected component"""
        component = set()
        stack = [start]

        while stack:
            node = stack.pop()
            if node not in visited:
                visited.add(node)
                component.add(node)
                stack.extend(adjacency.get(node, set()) - visited)

        return component

    def generate_stats(self) -> Dict:
        """Generate statistics about the memory graph"""
        stats = {
            'total_nodes': len(self.graph.nodes),
            'total_edges': len(self.graph.edges),
            'node_types': {},
            'avg_connections': 0,
            'most_connected': []
        }

        # Count node types
        for node in self.graph.nodes.values():
            stats['node_types'][node.type] = stats['node_types'].get(node.type, 0) + 1

        # Calculate connection stats
        if self.graph.nodes:
            connection_counts = {}
            for source, target, _ in self.graph.edges:
                connection_counts[source] = connection_counts.get(source, 0) + 1
                connection_counts[target] = connection_counts.get(target, 0) + 1

            if connection_counts:
                stats['avg_connections'] = sum(connection_counts.values()) / len(connection_counts)

                # Find most connected nodes
                sorted_nodes = sorted(connection_counts.items(), key=lambda x: x[1], reverse=True)
                stats['most_connected'] = [
                    (node_id, count) for node_id, count in sorted_nodes[:5]
                ]

        return stats
