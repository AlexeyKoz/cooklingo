"""
CLI commands for term index management.
"""

import click
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from ..term_index import get_term_index

console = Console()


@click.group('index')
def index_group():
    """Term index management commands."""
    pass


@index_group.command('stats')
@click.option('--detailed', is_flag=True, help='Show detailed breakdown')
def index_stats(detailed):
    """Show term index statistics and coverage."""
    console.print("\n[bold cyan]📇 Term Index Statistics[/bold cyan]\n")

    index = get_term_index()
    stats = index.get_stats()

    # Main statistics
    main_table = Table(title="Index Overview", show_header=True)
    main_table.add_column("Metric", style="cyan", width=30)
    main_table.add_column("Value", style="green")

    main_table.add_row("Total Terms", str(stats['total_terms']))
    main_table.add_row("Complete Terms", str(stats['complete_terms']))

    # Color-code completion percentage
    complete_pct = stats['complete_percentage']
    if complete_pct >= 80:
        pct_str = f"[green]{complete_pct}%[/green]"
    elif complete_pct >= 50:
        pct_str = f"[yellow]{complete_pct}%[/yellow]"
    else:
        pct_str = f"[red]{complete_pct}%[/red]"

    main_table.add_row("Completion Rate", pct_str)

    console.print(main_table)
    console.print()

    # Language coverage
    lang_table = Table(title="Language Coverage", show_header=True)
    lang_table.add_column("Language", style="cyan", width=20)
    lang_table.add_column("Has Translation", style="green", width=15)
    lang_table.add_column("Needs Translation", style="yellow", width=18)
    lang_table.add_column("Coverage", style="white", width=12)

    lang_table.add_row(
        "Russian",
        str(stats['has_russian']),
        str(stats['needs_russian']),
        f"{stats['russian_percentage']}%"
    )

    lang_table.add_row(
        "Hebrew",
        str(stats['has_hebrew']),
        str(stats['needs_hebrew']),
        f"{stats['hebrew_percentage']}%"
    )

    console.print(lang_table)
    console.print()

    # Memory index status
    memory_table = Table(title="Memory Index", show_header=True)
    memory_table.add_column("Metric", style="cyan", width=30)
    memory_table.add_column("Value", style="green")

    memory_table.add_row("Terms in Memory", str(stats['memory_index_size']))

    sync_status = "[green]✓ Synced[/green]" if stats['memory_synced'] else "[yellow]⚠ Out of sync[/yellow]"
    memory_table.add_row("Status", sync_status)

    console.print(memory_table)

    # Detailed breakdown
    if detailed:
        console.print("\n[bold cyan]Detailed Breakdown[/bold cyan]\n")

        # Show sample incomplete terms
        if stats['needs_russian'] > 0 or stats['needs_hebrew'] > 0:
            incomplete = index.get_incomplete_terms(limit=10)

            if incomplete:
                detail_table = Table(
                    title="Sample Incomplete Terms", show_header=True)
                detail_table.add_column("Term", style="cyan", width=25)
                detail_table.add_column("Type", style="yellow", width=15)
                detail_table.add_column("Russian", style="white", width=10)
                detail_table.add_column("Hebrew", style="white", width=10)

                for term in incomplete:
                    ru_status = "✓" if term['has_russian'] else "✗"
                    he_status = "✓" if term['has_hebrew'] else "✗"

                    detail_table.add_row(
                        term['term_english'][:22] +
                        "..." if len(term['term_english']
                                     ) > 25 else term['term_english'],
                        term['term_type'] or 'N/A',
                        ru_status,
                        he_status
                    )

                console.print(detail_table)

    console.print()


@index_group.command('rebuild')
@click.confirmation_option(prompt='This will rebuild the entire index. Continue?')
def index_rebuild():
    """Rebuild term index from terms and translations tables."""
    console.print("\n[bold cyan]🔨 Rebuilding Term Index[/bold cyan]\n")

    index = get_term_index()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("Rebuilding index...", total=None)

        count = index.rebuild_from_terms()

        progress.update(task, completed=True)

    if count > 0:
        console.print(f"\n[green]✓[/green] Rebuilt index with {count} terms")

        # Show updated stats
        stats = index.get_stats()
        console.print(
            f"[green]✓[/green] Complete terms: {stats['complete_terms']}")
        console.print(
            f"[green]✓[/green] Russian: {stats['has_russian']}, Hebrew: {stats['has_hebrew']}")
    else:
        console.print("\n[yellow]⚠[/yellow] No terms found or rebuild failed")

    console.print()


@index_group.command('refresh')
def index_refresh():
    """Reload memory index from database."""
    console.print("\n[bold cyan]🔄 Refreshing Memory Index[/bold cyan]\n")

    index = get_term_index()

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("Loading terms into memory...", total=None)

        count = index.refresh()

        progress.update(task, completed=True)

    console.print(f"[green]✓[/green] Loaded {count} terms into memory")
    console.print()


@index_group.command('check')
@click.argument('term')
def index_check(term):
    """Check if a term exists in the index."""
    index = get_term_index()

    # Make sure index is loaded
    if not index.is_loaded():
        console.print("[yellow]Loading index...[/yellow]")
        index.load_from_database()

    exists = index.exists(term)

    if exists:
        console.print(f"\n[green]✓[/green] Term exists in index: '{term}'")

        # Get term details
        from ..utils import normalize_term
        normalized = normalize_term(term)

        sql = """
            SELECT t.*, ti.has_russian, ti.has_hebrew, ti.is_complete
            FROM terms t
            JOIN term_index ti ON t.id = ti.term_id
            WHERE ti.term_key = ?
        """

        from ..database import get_database
        db = get_database()
        results = db.execute_query(sql, (normalized,))

        if results:
            term_data = results[0]

            table = Table(show_header=False)
            table.add_column("Property", style="cyan")
            table.add_column("Value", style="white")

            table.add_row("ID", str(term_data['id']))
            table.add_row("English", term_data['term_english'])
            table.add_row("Type", term_data['term_type'] or 'N/A')
            table.add_row("Category", term_data['category'] or 'N/A')
            table.add_row(
                "Has Russian", "✓" if term_data['has_russian'] else "✗")
            table.add_row(
                "Has Hebrew", "✓" if term_data['has_hebrew'] else "✗")
            table.add_row("Complete", "✓" if term_data['is_complete'] else "✗")

            console.print()
            console.print(table)
    else:
        console.print(
            f"\n[yellow]✗[/yellow] Term not found in index: '{term}'")

    console.print()


@index_group.command('list')
@click.option('--status', type=click.Choice(['all', 'complete', 'incomplete', 'needs-russian', 'needs-hebrew']),
              default='all', help='Filter by status')
@click.option('--limit', default=20, help='Maximum number to show')
def index_list(status, limit):
    """List terms from index."""
    console.print(f"\n[bold cyan]📋 Terms List ({status})[/bold cyan]\n")

    index = get_term_index()

    # Map status to internal format
    status_map = {
        'all': 'all',
        'complete': 'complete',
        'incomplete': 'incomplete',
        'needs-russian': 'needs_russian',
        'needs-hebrew': 'needs_hebrew'
    }

    internal_status = status_map.get(status, 'all')

    if internal_status == 'all':
        # Get all terms
        sql = """
            SELECT t.*, ti.has_russian, ti.has_hebrew, ti.is_complete
            FROM terms t
            JOIN term_index ti ON t.id = ti.term_id
            ORDER BY t.created_at DESC
            LIMIT ?
        """
        from ..database import get_database
        db = get_database()
        terms = db.execute_query(sql, (limit,))
    else:
        terms = index.get_terms_by_status(internal_status, limit)

    if not terms:
        console.print("[yellow]No terms found.[/yellow]\n")
        return

    table = Table(show_header=True)
    table.add_column("#", style="dim", width=5)
    table.add_column("Term", style="cyan", width=25)
    table.add_column("Type", style="yellow", width=12)
    table.add_column("RU", style="white", width=5)
    table.add_column("HE", style="white", width=5)
    table.add_column("Status", style="green", width=10)

    for i, term in enumerate(terms, 1):
        ru = "✓" if term['has_russian'] else "✗"
        he = "✓" if term['has_hebrew'] else "✗"
        status_icon = "✓" if term['is_complete'] else "⋯"

        term_text = term['term_english']
        if len(term_text) > 23:
            term_text = term_text[:20] + "..."

        table.add_row(
            str(i),
            term_text,
            term['term_type'] or 'N/A',
            ru,
            he,
            status_icon
        )

    console.print(table)
    console.print(
        f"\nShowing {len(terms)} of {index.get_stats()['total_terms']} total terms")
    console.print()


@index_group.command('load')
def index_load():
    """Load index into memory (if not already loaded)."""
    console.print("\n[bold cyan]⬆️  Loading Term Index[/bold cyan]\n")

    index = get_term_index()

    if index.is_loaded():
        console.print("[yellow]ℹ[/yellow] Index already loaded")
        stats = index.get_stats()
        console.print(
            f"[green]✓[/green] {stats['total_terms']} terms in memory")
    else:
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            console=console
        ) as progress:
            task = progress.add_task("Loading terms...", total=None)
            count = index.load_from_database()
            progress.update(task, completed=True)

        console.print(f"[green]✓[/green] Loaded {count} terms into memory")

    console.print()
