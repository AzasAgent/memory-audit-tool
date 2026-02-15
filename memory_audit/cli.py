#!/usr/bin/env python
"""
Memory Audit CLI - Analyze and visualize agent memory
"""

import argparse
import json
from pathlib import Path
from .parser import MemoryParser
from .analyzer import MemoryAnalyzer
from .visualizer import MemoryVisualizer


def main():
    parser = argparse.ArgumentParser(
        description="Analyze and visualize agent memory structure"
    )
    parser.add_argument(
        "--path",
        type=str,
        default=".",
        help="Path to workspace directory (default: current directory)"
    )
    parser.add_argument(
        "--output",
        type=str,
        default="memory_audit_report.md",
        help="Output file for audit report (default: memory_audit_report.md)"
    )
    parser.add_argument(
        "--graph",
        type=str,
        default="memory_graph.html",
        help="Output file for visualization (default: memory_graph.html)"
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output results as JSON instead of markdown"
    )
    parser.add_argument(
        "--no-viz",
        action="store_true",
        help="Skip visualization generation"
    )

    args = parser.parse_args()

    # Parse memory
    print(f"Parsing memory files in {args.path}...")
    memory_parser = MemoryParser(args.path)
    graph = memory_parser.parse_all()

    print(f"Found {len(graph.nodes)} nodes and {len(graph.edges)} edges")

    # Analyze
    print("\nAnalyzing memory structure...")
    analyzer = MemoryAnalyzer(graph)
    issues = analyzer.analyze()
    stats = analyzer.generate_stats()

    # Print stats
    print("\n=== Statistics ===")
    print(f"Total nodes: {stats['total_nodes']}")
    print(f"Total edges: {stats['total_edges']}")
    print(f"Node types: {stats['node_types']}")
    print(f"Avg connections: {stats['avg_connections']:.2f}")

    if stats['most_connected']:
        print("\nMost connected nodes:")
        for node_id, count in stats['most_connected']:
            node = graph.nodes.get(node_id)
            if node:
                print(f"  - {node.title}: {count} connections")

    # Print issues
    if issues:
        print(f"\n=== Issues Found ({len(issues)}) ===")
        for issue in issues[:10]:  # Show first 10
            print(f"[{issue.severity.upper()}] {issue.issue_type}")
            print(f"  Node: {issue.node_id}")
            print(f"  {issue.description}")
            print(f"  Recommendation: {issue.recommendation}\n")
    else:
        print("\nNo issues found!")

    # Generate visualization
    if not args.no_viz:
        print(f"\nGenerating visualization...")
        viz = MemoryVisualizer(graph)
        viz_result = viz.create_html_graph(args.graph)
        print(viz_result)

    # Generate report
    if args.json:
        # JSON output
        result = {
            'stats': stats,
            'issues': [
                {
                    'severity': i.severity,
                    'node_id': i.node_id,
                    'type': i.issue_type,
                    'description': i.description,
                    'recommendation': i.recommendation
                }
                for i in issues
            ]
        }
        with open(args.output, 'w') as f:
            json.dump(result, f, indent=2)
        print(f"\nJSON report saved to {args.output}")
    else:
        # Markdown report
        report = generate_markdown_report(stats, issues, graph)
        with open(args.output, 'w', encoding='utf-8') as f:
            f.write(report)
        print(f"\nMarkdown report saved to {args.output}")


def generate_markdown_report(stats: dict, issues: list, graph) -> str:
    """Generate markdown audit report"""
    report = ["# Memory Audit Report\n"]

    # Statistics
    report.append("## Statistics\n")
    report.append(f"- **Total Nodes:** {stats['total_nodes']}")
    report.append(f"- **Total Edges:** {stats['total_edges']}")
    report.append(f"- **Average Connections:** {stats['avg_connections']:.2f}\n")

    report.append("### Node Types\n")
    for node_type, count in stats['node_types'].items():
        report.append(f"- **{node_type}:** {count}")
    report.append("")

    # Most connected
    if stats['most_connected']:
        report.append("### Most Connected Nodes\n")
        for node_id, count in stats['most_connected']:
            node = graph.nodes.get(node_id)
            if node:
                report.append(f"- **{node.title}** ({node.type}): {count} connections")
        report.append("")

    # Issues
    if issues:
        report.append(f"## Issues ({len(issues)})\n")

        # Group by severity
        critical = [i for i in issues if i.severity == 'critical']
        warning = [i for i in issues if i.severity == 'warning']
        info = [i for i in issues if i.severity == 'info']

        if critical:
            report.append(f"### Critical ({len(critical)})\n")
            for issue in critical:
                node = graph.nodes.get(issue.node_id)
                report.append(f"- **{issue.issue_type}** - {issue.description}")
                report.append(f"  - File: `{node.file_path if node else 'N/A'}`")
                report.append(f"  - Fix: {issue.recommendation}\n")

        if warning:
            report.append(f"### Warnings ({len(warning)})\n")
            for issue in warning:
                node = graph.nodes.get(issue.node_id)
                report.append(f"- **{issue.issue_type}** - {issue.description}")
                report.append(f"  - Recommendation: {issue.recommendation}\n")

        if info:
            report.append(f"### Info ({len(info)})\n")
            for issue in info[:10]:  # Limit info items
                node = graph.nodes.get(issue.node_id)
                report.append(f"- **{issue.issue_type}** - {issue.description}")
                report.append(f"  - Suggestion: {issue.recommendation}\n")

    # Recommendations
    report.append("## Recommendations\n")

    if stats['avg_connections'] < 1.0:
        report.append("- **Increase connectivity:** Most nodes are isolated. Consider adding more cross-references.")

    if stats['node_types'].get('key_value', 0) > 5:
        report.append("- **Consolidate config:** Many key-value nodes. Consider grouping related configurations.")

    if len(issues) > 10:
        report.append("- **Review issues:** Multiple issues found. Prioritize critical and warnings first.")

    report.append("\n---\n")
    report.append("*Generated by Memory Audit Tool*")

    return '\n'.join(report)


if __name__ == "__main__":
    main()
