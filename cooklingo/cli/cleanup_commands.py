"""
CLI commands for database cleanup operations.
"""

import click
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn

from ..database import get_database
from ..term_index import get_term_index
from ..utils import is_valid_term, normalize_term

console = Console()


@click.group('cleanup')
def cleanup_group():
    """Database cleanup commands."""
    pass


@cleanup_group.command('invalid-terms')
@click.option('--dry-run', is_flag=True, help='Preview without deleting')
@click.option('--yes', is_flag=True, help='Skip confirmation')
def cleanup_invalid_terms(dry_run, yes):
    """Remove invalid terms from database (test terms, HTML garbage, etc.)."""
    console.print("\n[bold cyan]🧹 Cleaning Up Invalid Terms[/bold cyan]\n")

    db = get_database()

    # Get all terms
    sql = "SELECT id, term_english FROM terms"
    all_terms = db.execute_query(sql)

    # Find invalid terms
    invalid_terms = []
    for term in all_terms:
        if not is_valid_term(term['term_english']):
            invalid_terms.append(term)

    console.print(
        f"Found {len(invalid_terms)} invalid terms out of {len(all_terms)} total\n")

    if not invalid_terms:
        console.print("[green]✓[/green] No invalid terms found!")
        return

    # Show sample
    sample_table = Table(title="Sample Invalid Terms", show_header=True)
    sample_table.add_column("#", style="dim", width=5)
    sample_table.add_column("Term", style="yellow", width=60)
    sample_table.add_column("Reason", style="red", width=30)

    for i, term in enumerate(invalid_terms[:20], 1):
        term_text = term['term_english']
        if len(term_text) > 57:
            term_text = term_text[:57] + "..."

        # Determine reason
        normalized = normalize_term(term['term_english'])
        if normalized.startswith('test_'):
            reason = "Test term"
        elif '<' in term['term_english'] or '&' in term['term_english']:
            reason = "HTML garbage"
        elif len(normalized) < 2:
            reason = "Too short"
        elif len(normalized.split()) > 10:
            reason = "Too long/sentence"
        else:
            reason = "Invalid format"

        sample_table.add_row(str(i), term_text, reason)

    console.print(sample_table)

    if len(invalid_terms) > 20:
        console.print(f"\n... and {len(invalid_terms) - 20} more\n")

    if dry_run:
        console.print("\n[yellow]Dry run - no changes made[/yellow]\n")
        return

    # Confirm deletion
    if not yes:
        confirm = click.confirm(
            f"\nDelete {len(invalid_terms)} invalid terms?",
            default=False
        )
        if not confirm:
            console.print("\n[yellow]Cancelled[/yellow]\n")
            return

    # Delete invalid terms
    console.print("\n[cyan]Deleting invalid terms...[/cyan]\n")

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("Deleting...", total=len(invalid_terms))

        for term in invalid_terms:
            db.execute_update("DELETE FROM terms WHERE id = ?", (term['id'],))
            progress.advance(task)

    console.print(
        f"\n[green]✓[/green] Deleted {len(invalid_terms)} invalid terms")

    # Rebuild index
    console.print("\n[cyan]Rebuilding term index...[/cyan]")
    index = get_term_index()
    count = index.rebuild_from_terms()
    console.print(f"[green]✓[/green] Rebuilt index with {count} terms\n")


@cleanup_group.command('duplicates')
@click.option('--dry-run', is_flag=True, help='Preview without deleting')
@click.option('--yes', is_flag=True, help='Skip confirmation')
def cleanup_duplicates(dry_run, yes):
    """Remove duplicate terms (keeping the oldest)."""
    console.print("\n[bold cyan]🧹 Finding Duplicate Terms[/bold cyan]\n")

    db = get_database()

    # Find duplicates by normalized term
    sql = """
        SELECT term_english_normalized, COUNT(*) as count, MIN(id) as keep_id
        FROM terms
        GROUP BY term_english_normalized
        HAVING count > 1
    """

    duplicates = db.execute_query(sql)

    if not duplicates:
        console.print("[green]✓[/green] No duplicates found!\n")
        return

    console.print(f"Found {len(duplicates)} sets of duplicates\n")

    # Show details
    dup_table = Table(title="Duplicate Terms", show_header=True)
    dup_table.add_column("Term", style="cyan", width=40)
    dup_table.add_column("Count", style="yellow", width=10)
    dup_table.add_column("Keep ID", style="green", width=10)

    for dup in duplicates[:20]:
        dup_table.add_row(
            dup['term_english_normalized'][:37] + "..." if len(
                dup['term_english_normalized']) > 40 else dup['term_english_normalized'],
            str(dup['count']),
            str(dup['keep_id'])
        )

    console.print(dup_table)

    if dry_run:
        console.print("\n[yellow]Dry run - no changes made[/yellow]\n")
        return

    # Confirm deletion
    if not yes:
        confirm = click.confirm(
            f"\nRemove {len(duplicates)} sets of duplicates?",
            default=False
        )
        if not confirm:
            console.print("\n[yellow]Cancelled[/yellow]\n")
            return

    # Delete duplicates (keeping oldest)
    console.print("\n[cyan]Removing duplicates...[/cyan]\n")

    total_deleted = 0
    for dup in duplicates:
        sql_delete = """
            DELETE FROM terms 
            WHERE term_english_normalized = ? AND id != ?
        """
        deleted = db.execute_update(
            sql_delete, (dup['term_english_normalized'], dup['keep_id']))
        total_deleted += deleted

    console.print(
        f"\n[green]✓[/green] Removed {total_deleted} duplicate terms")

    # Rebuild index
    console.print("\n[cyan]Rebuilding term index...[/cyan]")
    index = get_term_index()
    count = index.rebuild_from_terms()
    console.print(f"[green]✓[/green] Rebuilt index with {count} terms\n")


@cleanup_group.command('stats')
def cleanup_stats():
    """Show statistics about database quality."""
    console.print("\n[bold cyan]📊 Database Quality Statistics[/bold cyan]\n")

    db = get_database()

    # Total terms
    total_sql = "SELECT COUNT(*) as count FROM terms"
    total = db.execute_query(total_sql)[0]['count']

    # Get all terms for analysis
    all_terms_sql = "SELECT term_english FROM terms"
    all_terms = db.execute_query(all_terms_sql)

    # Analyze
    invalid_count = sum(
        1 for t in all_terms if not is_valid_term(t['term_english']))
    test_terms = sum(
        1 for t in all_terms if t['term_english'].lower().startswith('test_'))
    html_terms = sum(
        1 for t in all_terms if '<' in t['term_english'] or '&' in t['term_english'])
    long_terms = sum(1 for t in all_terms if len(
        t['term_english'].split()) > 10)

    # Find duplicates
    dup_sql = """
        SELECT COUNT(DISTINCT term_english_normalized) as unique_count
        FROM terms
    """
    unique_count = db.execute_query(dup_sql)[0]['unique_count']
    duplicate_sets = total - unique_count

    # Display
    stats_table = Table(title="Database Quality", show_header=True)
    stats_table.add_column("Metric", style="cyan", width=30)
    stats_table.add_column("Count", style="white", width=10)
    stats_table.add_column("Percentage", style="yellow", width=12)

    stats_table.add_row("Total Terms", str(total), "100%")
    stats_table.add_row("Valid Terms", str(total - invalid_count),
                        f"{(total - invalid_count)/total*100:.1f}%")
    stats_table.add_row("Invalid Terms", str(invalid_count),
                        f"{invalid_count/total*100:.1f}%" if total > 0 else "0%")
    stats_table.add_row("Test Terms", str(test_terms),
                        f"{test_terms/total*100:.1f}%" if total > 0 else "0%")
    stats_table.add_row("HTML Garbage", str(html_terms),
                        f"{html_terms/total*100:.1f}%" if total > 0 else "0%")
    stats_table.add_row("Too Long", str(long_terms),
                        f"{long_terms/total*100:.1f}%" if total > 0 else "0%")
    stats_table.add_row("Duplicate Sets", str(duplicate_sets),
                        f"{duplicate_sets/total*100:.1f}%" if total > 0 else "0%")

    console.print(stats_table)
    console.print()
