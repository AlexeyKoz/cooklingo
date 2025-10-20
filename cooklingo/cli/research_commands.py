"""
CLI commands for research operations.
"""

import click
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn

from ..agents import get_research_agent

console = Console()


@click.command('research')
@click.option('--topics', '-t', multiple=True, required=True, help='Topics to research')
@click.option('--batch-size', '-b', default=20, help='Maximum terms to discover')
@click.option('--min-length', default=3, help='Minimum term length')
def research_command(topics, batch_size, min_length):
    """
    Research and discover new cooking terms.

    Searches the web for cooking-related content and extracts
    potential cooking terms, automatically avoiding duplicates.

    Examples:

        # Research basic cooking
        cooklingo research -t "basic cooking techniques"

        # Multiple topics
        cooklingo research -t "baking methods" -t "knife skills"

        # Large batch
        cooklingo research -t "culinary techniques" -b 50
    """
    console.print(
        "\n[bold cyan]🔍 Research Agent - Discovering Terms[/bold cyan]\n")

    # Show topics
    console.print("[cyan]Search topics:[/cyan]")
    for i, topic in enumerate(topics, 1):
        console.print(f"  {i}. {topic}")

    console.print(f"\n[cyan]Batch size:[/cyan] {batch_size}")
    console.print(f"[cyan]Min length:[/cyan] {min_length}\n")

    # Get agent
    agent = get_research_agent()

    # Run with progress
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        console=console
    ) as progress:
        task = progress.add_task("Researching...", total=None)

        # Discover terms
        result = agent.discover_terms(
            search_topics=list(topics),
            batch_size=batch_size,
            min_term_length=min_length
        )

        progress.update(task, completed=True)

    # Show results
    stats = result['stats']

    console.print("\n[bold green]✓ Research Complete![/bold green]\n")

    # Results table
    results_table = Table(title="Results", show_header=True)
    results_table.add_column("Metric", style="cyan", width=30)
    results_table.add_column("Value", style="green")

    results_table.add_row("Duration", f"{stats['duration_seconds']}s")
    results_table.add_row("Terms Discovered", str(stats['terms_discovered']))
    results_table.add_row("New Terms Added", str(stats['items_processed']))
    results_table.add_row("Terms Skipped", str(stats['items_skipped']))
    results_table.add_row("Searches Made", str(stats['searches_made']))
    results_table.add_row("Cache Hits", str(stats['searches_cached']))

    console.print(results_table)

    # Show new terms
    if result['new_terms']:
        console.print(f"\n[cyan]New terms added:[/cyan]")
        for i, term in enumerate(result['new_terms'][:20], 1):
            console.print(f"  {i}. {term}")

        if len(result['new_terms']) > 20:
            console.print(f"  ... and {len(result['new_terms']) - 20} more")

    # Efficiency info
    total_searches = stats['searches_made'] + stats['searches_cached']
    if total_searches > 0:
        cache_rate = (stats['searches_cached'] / total_searches) * 100
        console.print(f"\n[dim]Cache efficiency: {cache_rate:.1f}%[/dim]")

    console.print()


@click.command('research-terms')
@click.argument('terms', nargs=-1, required=True)
def research_terms_command(terms):
    """
    Research specific cooking terms.

    Looks up specific terms you provide and adds them
    to the database if they don't exist.

    Examples:

        cooklingo research-terms "blanch" "julienne" "sauté"
    """
    console.print("\n[bold cyan]🔍 Researching Specific Terms[/bold cyan]\n")

    console.print(f"[cyan]Terms to research:[/cyan] {len(terms)}")
    for i, term in enumerate(terms, 1):
        console.print(f"  {i}. {term}")

    console.print()

    # Get agent
    agent = get_research_agent()

    # Research
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("Researching terms...", total=None)

        result = agent.search_specific_terms(list(terms))

        progress.update(task, completed=True)

    # Show results
    stats = result['stats']

    console.print("\n[bold green]✓ Research Complete![/bold green]\n")

    results_table = Table(show_header=True)
    results_table.add_column("Metric", style="cyan")
    results_table.add_column("Value", style="green")

    results_table.add_row("New Terms Added", str(stats['items_processed']))
    results_table.add_row("Already Existed", str(stats['items_skipped']))
    results_table.add_row("Failed", str(stats['items_failed']))

    console.print(results_table)

    if result['new_terms']:
        console.print(f"\n[cyan]Added terms:[/cyan]")
        for term in result['new_terms']:
            console.print(f"  ✓ {term}")

    console.print()
