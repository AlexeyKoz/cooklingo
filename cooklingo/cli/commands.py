"""
Main CLI commands for CookLingo.
"""
# At the top with other imports
from .batch_commands import batch_run, translate_term
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

from ..config import get_config
from ..database import get_database
from .cache_commands import cache_group
from .index_commands import index_group
from .research_commands import research_command, research_terms_command
from .cleanup_commands import cleanup_group

console = Console()


@click.group()
def cli():
    """
    🍳 CookLingo - Cooking Terminology Database Builder

    AI-powered system for discovering, translating, and managing
    multilingual cooking terminology.
    """
    pass


@cli.command()
@click.option('--force', is_flag=True, help='Recreate database if exists')
def init(force):
    """
    Initialize CookLingo database.

    Creates all necessary tables, indexes, and triggers.
    """
    console.print(
        "\n[bold cyan]🍳 CookLingo Database Initialization[/bold cyan]\n")

    config = get_config()
    db = get_database()

    # Check if database already exists
    if db.database_exists() and not force:
        console.print("[yellow]⚠️  Database already exists![/yellow]")
        console.print(f"   Location: {db.db_path}")
        console.print("\n   Use --force to recreate database")

        # Show database info
        info = db.get_database_info()
        if 'error' not in info:
            table = Table(title="Current Database")
            table.add_column("Metric", style="cyan")
            table.add_column("Value", style="green")

            table.add_row("Terms", str(info.get('terms_count', 0)))
            table.add_row("Translations", str(
                info.get('translations_count', 0)))
            table.add_row("Complete Terms", str(
                info.get('complete_terms_count', 0)))
            table.add_row("Cache Entries", str(info.get('cache_entries', 0)))
            table.add_row("Database Size", f"{info.get('size_mb', 0)} MB")

            console.print("\n")
            console.print(table)
        return

    # Initialize database
    console.print("[cyan]Creating database tables...[/cyan]")
    success = db.init_database()

    if success:
        console.print("\n[green]✓[/green] Database initialized successfully!")
        console.print(f"[green]✓[/green] Location: {db.db_path}")

        # Show table summary
        console.print("\n[cyan]Created tables:[/cyan]")
        tables = [
            "terms", "translations", "search_cache",
            "term_index", "agent_stats", "sync_log"
        ]
        for table in tables:
            console.print(f"  [green]✓[/green] {table}")

        console.print("\n[bold green]🎉 Ready to start![/bold green]")
        console.print("\nNext steps:")
        console.print(
            "  1. python -m cooklingo.main research -t \"basic cooking\"")
        console.print("  2. python -m cooklingo.main batch-run --language ru")

    else:
        console.print("\n[red]❌ Failed to initialize database[/red]")
        console.print("   Check error messages above")


@cli.command()
def info():
    """Show database and configuration information."""
    console.print("\n[bold cyan]🍳 CookLingo System Information[/bold cyan]\n")

    config = get_config()
    db = get_database()

    # Configuration info
    config_table = Table(title="Configuration", show_header=True)
    config_table.add_column("Setting", style="cyan", width=30)
    config_table.add_column("Value", style="white")

    config_table.add_row("Database Path", str(config.database_path))
    config_table.add_row("Source Language", config.source_language)
    config_table.add_row("Target Languages",
                         ", ".join(config.target_languages))
    config_table.add_row("Cache TTL", f"{config.cache_ttl_hours} hours")
    config_table.add_row("Batch Size", str(config.batch_size))
    config_table.add_row("Min Confidence for Sync",
                         f"{config.min_confidence_for_sync}%")

    # API Keys status
    groq_status = "✓ Set" if config.groq_api_key else "✗ Missing"
    brave_status = "✓ Set" if config.brave_api_key else "✗ Missing"

    config_table.add_row("Groq API Key", groq_status)
    config_table.add_row("Brave API Key", brave_status)

    console.print(config_table)
    console.print()

    # Database info
    db_info = db.get_database_info()

    if db_info.get('exists'):
        db_table = Table(title="Database Status", show_header=True)
        db_table.add_column("Metric", style="cyan", width=30)
        db_table.add_column("Value", style="green")

        if 'error' in db_info:
            db_table.add_row("Status", f"[red]Error: {db_info['error']}[/red]")
        else:
            db_table.add_row("Status", "[green]✓ Active[/green]")
            db_table.add_row("Size", f"{db_info.get('size_mb', 0)} MB")
            db_table.add_row("Total Terms", str(db_info.get('terms_count', 0)))
            db_table.add_row("Translations", str(
                db_info.get('translations_count', 0)))
            db_table.add_row("Complete Terms", str(
                db_info.get('complete_terms_count', 0)))
            db_table.add_row("Cache Entries", str(
                db_info.get('cache_entries', 0)))

        console.print(db_table)
    else:
        console.print(Panel(
            "[yellow]Database not initialized. Run: python -m cooklingo.main init[/yellow]",
            title="Database Status",
            border_style="yellow"
        ))

    console.print()


# Add command groups and commands
cli.add_command(cache_group)
cli.add_command(index_group)
cli.add_command(research_command)
cli.add_command(research_terms_command)
cli.add_command(cleanup_group)
cli.add_command(batch_run)
cli.add_command(translate_term)


if __name__ == '__main__':
    cli()
