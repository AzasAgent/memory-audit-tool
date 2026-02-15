"""
Memory Visualizer - Create interactive HTML graph visualization
"""

from typing import Optional
from pathlib import Path
from .parser import MemoryGraph


class MemoryVisualizer:
    """Create visualizations from memory graph"""

    def __init__(self, graph: MemoryGraph):
        self.graph = graph

    def create_html_graph(self, output_path: str = "memory_graph.html") -> str:
        """Create interactive HTML visualization using pyvis"""

        try:
            from pyvis.network import Network
        except ImportError:
            return "Error: pyvis not installed. Run: pip install pyvis"

        # Create network
        net = Network(height="750px", width="100%", bgcolor="#222222", font_color="white")

        # Color scheme for node types
        colors = {
            'topic': '#4CAF50',
            'decision': '#2196F3',
            'contact': '#FF9800',
            'skill': '#9C27B0',
            'key_value': '#F44336'
        }

        # Add nodes
        for node_id, node in self.graph.nodes.items():
            color = colors.get(node.type, '#607D8B')
            label = node.title[:30]  # Truncate long titles

            net.add_node(
                node_id,
                label=label,
                title=f"{node.type.upper()}: {node.title}",
                color=color,
                size=20
            )

        # Add edges (only if both nodes exist)
        node_ids = set(self.graph.nodes.keys())
        for source, target, rel_type in self.graph.edges:
            if source in node_ids and target in node_ids:
                net.add_edge(source, target, title=rel_type)

        # Set physics layout
        net.barnes_hut(gravity=-4000, central_gravity=0.3, spring_length=200)

        # Save
        output_file = Path(output_path)
        net.save_graph(str(output_file))

        return f"Visualization saved to {output_path}"


if __name__ == "__main__":
    # Test visualizer
    from .parser import MemoryParser

    parser = MemoryParser("C:\\Users\\azasc\\.openclaw\\workspace")
    graph = parser.parse_all()

    viz = MemoryVisualizer(graph)
    result = viz.create_html_graph("test_graph.html")
    print(result)
