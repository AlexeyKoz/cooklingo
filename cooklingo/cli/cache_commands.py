"""
CLI commands for cache management.
"""

import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from ..cache import get_cache

console = Console()


@click.group('cache')
def cache_group():
    """Cache management commands."""
    pass


@cache_group.command('stats')
@click.option('--detailed', is_flag=True, help='Show detailed statistics')
def cache_stats(detailed):
    """Show cache statistics and efficiency metrics."""
    console.print("\n[bold cyan]📊 Cache Statistics[/bold cyan]\n")

    cache = get_cache()
    stats = cache.get_cache_stats()
    efficiency = cache.get_cache_efficiency()

    # Main statistics table
    main_table = Table(title="Cache Overview", show_header=True)
    main_table.add_column("Metric", style="cyan", width=25)
    main_table.add_column("Value", style="green")

    main_table.add_row("Total Entries", str(stats['total_entries']))
    main_table.add_row("Valid Entries", str(stats['valid_entries']))
    main_table.add_row("Expired Entries",
                       f"[yellow]{stats['expired_entries']}[/yellow]")
    main_table.add_row("Cache Size", f"{stats['size_mb']} MB")

    console.print(main_table)
    console.print()

    # Session statistics
    session_table = Table(title="Current Session", show_header=True)
    session_table.add_column("Metric", style="cyan", width=25)
    session_table.add_column("Value", style="green")

    session = stats['session_stats']
    session_table.add_row("Cache Hits", str(session['hits']))
    session_table.add_row("Cache Misses", str(session['misses']))
    session_table.add_row("New Inserts", str(session['inserts']))

    # Color code hit rate
    hit_rate = session['hit_rate']
    if hit_rate >= 70:
        hit_rate_str = f"[green]{hit_rate}%[/green]"
    elif hit_rate >= 50:
        hit_rate_str = f"[yellow]{hit_rate}%[/yellow]"
    else:
        hit_rate_str = f"[red]{hit_rate}%[/red]"

    session_table.add_row("Hit Rate", hit_rate_str)

    console.print(session_table)
    console.print()

    # Efficiency metrics
    eff_table = Table(title="Efficiency Metrics", show_header=True)
    eff_table.add_column("Metric", style="cyan", width=25)
    eff_table.add_column("Value", style="green")

    eff_table.add_row("API Calls Saved", str(efficiency['api_calls_saved']))
    eff_table.add_row("Efficiency Score", f"{efficiency['efficiency_score']}%")
    eff_table.add_row("Valid Cache Ratio",
                      f"{efficiency['valid_cache_ratio']}%")

    console.print(eff_table)

    # Breakdown by type
    if stats['by_type']:
        console.print()
        type_table = Table(title="Cache by Search Type", show_header=True)
        type_table.add_column("Type", style="cyan")
        type_table.add_column("Count", style="green")

        for search_type, count in stats['by_type'].items():
            type_table.add_row(search_type, str(count))

        console.print(type_table)

    # Detailed view
    if detailed:
        console.print()
        recent = cache.get_recent_searches(limit=10)

        if recent:
            recent_table = Table(title="Recent Searches", show_header=True)
            recent_table.add_column("Query", style="cyan", width=40)
            recent_table.add_column("Type", style="yellow", width=20)
            recent_table.add_column("Results", style="green", width=10)
            recent_table.add_column("Time", style="white", width=20)

            for search in recent:
                query = search['search_query']
                if len(query) > 37:
                    query = query[:37] + "..."

                useful = "✓" if search['was_useful'] else ""

                recent_table.add_row(
                    query + f" {useful}",
                    search['search_type'],
                    str(search['result_count']),
                    search['searched_at'][:19] if search['searched_at'] else "N/A"
                )

            console.print(recent_table)

    console.print()


@cache_group.command('clear')
@click.option('--older-than', type=int, help='Clear entries older than N hours')
@click.option('--type', 'search_type', help='Clear specific search type only')
@click.option('--expired', is_flag=True, help='Clear only expired entries')
@click.option('--all', 'clear_all', is_flag=True, help='Clear all cache entries')
@click.confirmation_option(prompt='Are you sure you want to clear cache?')
def cache_clear(older_than, search_type, expired, clear_all):
    """Clear cache entries."""
    console.print("\n[bold cyan]🗑️  Clearing Cache[/bold cyan]\n")

    cache = get_cache()

    if expired:
        deleted = cache.cleanup_expired()
        console.print(f"[green]✓[/green] Removed {deleted} expired entries")
    elif clear_all:
        deleted = cache.clear_cache()
        console.print(
            f"[green]✓[/green] Cleared all cache ({deleted} entries)")
    elif older_than:
        deleted = cache.clear_cache(
            older_than_hours=older_than, search_type=search_type)
        msg = f"Removed {deleted} entries older than {older_than} hours"
        if search_type:
            msg += f" (type: {search_type})"
        console.print(f"[green]✓[/green] {msg}")
    elif search_type:
        deleted = cache.clear_cache(search_type=search_type)
        console.print(
            f"[green]✓[/green] Removed {deleted} entries of type '{search_type}'")
    else:
        console.print(
            "[yellow]⚠️  No clear option specified. Use --help for options.[/yellow]")
        return

    # Show updated stats
    stats = cache.get_cache_stats()
    console.print(
        f"\nRemaining entries: {stats['valid_entries']} valid, {stats['expired_entries']} expired")
    console.print()


@cache_group.command('cleanup')
def cache_cleanup():
    """Remove all expired cache entries."""
    console.print("\n[bold cyan]🧹 Cleaning Up Cache[/bold cyan]\n")

    cache = get_cache()
    deleted = cache.cleanup_expired()

    if deleted > 0:
        console.print(f"[green]✓[/green] Removed {deleted} expired entries")
    else:
        console.print("[green]✓[/green] No expired entries found")

    stats = cache.get_cache_stats()
    console.print(
        f"\nCurrent cache: {stats['valid_entries']} valid entries, {stats['size_mb']} MB")
    console.print()


@cache_group.command('info')
@click.argument('query')
def cache_info(query):
    """Check if a specific query is cached."""
    cache = get_cache()

    is_cached = cache.is_cache_valid(query)

    if is_cached:
        console.print(f"\n[green]✓[/green] Query is cached: '{query}'")
        cached_data = cache.get_cached_search(query)

        if cached_data:
            # Show basic info about cached data
            result_count = 0
            if isinstance(cached_data, dict):
                if 'web' in cached_data and 'results' in cached_data['web']:
                    result_count = len(cached_data['web']['results'])
                elif 'results' in cached_data:
                    result_count = len(cached_data['results'])

            console.print(f"Results: {result_count}")
    else:
        console.print(f"\n[yellow]✗[/yellow] Query not cached: '{query}'")

    console.print()


@cache_group.command('reset-stats')
def cache_reset_stats():
    """Reset session statistics."""
    cache = get_cache()
    cache.reset_session_stats()
    console.print("\n[green]✓[/green] Session statistics reset\n")
