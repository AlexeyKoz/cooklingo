"""
Manual test script for Brave Search.
Interactive testing with real queries.
"""

from cooklingo.services import get_brave_service
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()


def display_results(results, max_results=5):
    """Display search results nicely."""
    if not results:
        console.print("[yellow]No results returned[/yellow]")
        return

    web_results = results.get('web', {}).get('results', [])

    if not web_results:
        console.print("[yellow]No web results found[/yellow]")
        return

    console.print(f"\n[green]Found {len(web_results)} results[/green]\n")

    for i, result in enumerate(web_results[:max_results], 1):
        title = result.get('title', 'No title')
        url = result.get('url', 'No URL')
        description = result.get('description', 'No description')

        # Truncate description
        if len(description) > 150:
            description = description[:147] + "..."

        console.print(f"[bold cyan]{i}. {title}[/bold cyan]")
        console.print(f"   [dim]{url}[/dim]")
        console.print(f"   {description}\n")


def test_query(query):
    """Test a single query."""
    console.print(f"\n[bold]Searching for:[/bold] '{query}'")
    console.print("[dim]Please wait...[/dim]\n")

    brave = get_brave_service()
    results = brave.search(query)

    if results:
        display_results(results)

        # Show extracted terms
        terms = brave.extract_cooking_terms(results)
        if terms:
            console.print(
                f"[cyan]Extracted {len(terms)} cooking terms:[/cyan]")
            console.print(", ".join(terms[:15]))
            if len(terms) > 15:
                console.print(f"[dim]... and {len(terms) - 15} more[/dim]")
    else:
        console.print("[red]Search failed[/red]")

    # Show stats
    stats = brave.get_stats()
    console.print(f"\n[dim]Stats: {stats['api_calls']} API calls, " +
                  f"{stats['cache_hits']} cache hits, " +
                  f"{stats['cache_hit_rate']}% hit rate[/dim]")


def main():
    """Run interactive tests."""
    console.print(Panel.fit(
        "[bold cyan]Brave Search Manual Test[/bold cyan]\n" +
        "Test different queries and see results",
        border_style="cyan"
    ))

    # Test queries
    test_queries = [
        "cooking techniques for beginners",
        "sauté cooking method",
        "julienne knife technique",
        "blanching vegetables",
        "обжаривать cooking",  # Russian
    ]

    for query in test_queries:
        test_query(query)

        console.print("\n" + "-"*60 + "\n")

        # Pause between queries
        input("Press Enter for next query...")

    console.print("\n[green]✓ Manual testing complete![/green]\n")


if __name__ == '__main__':
    main()
