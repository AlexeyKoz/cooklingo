"""
CLI commands for batch translation operations.
"""

import click
from rich.console import Console
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
from rich.panel import Panel

from ..agents import get_translation_agent

console = Console()


@click.command('batch-run')
@click.option('--language', '-l',
              type=click.Choice(['ru', 'he', 'both'], case_sensitive=False),
              default='both',
              help='Target language(s)')
@click.option('--batch-size', '-b', default=50, help='Maximum terms to translate')
@click.option('--validate/--no-validate', default=True, help='Validate translations with web search')
@click.option('--min-confidence', default=60, help='Minimum confidence score to save')
def batch_run(language, batch_size, validate, min_confidence):
    """
    Translate batch of terms to target language(s).

    Translates terms that don't have translations yet,
    using Groq AI and optionally validating with web search.

    Examples:

        # Translate to Russian
        cooklingo batch-run -l ru -b 20

        # Translate to Hebrew without validation
        cooklingo batch-run -l he --no-validate

        # Translate to both languages
        cooklingo batch-run -l both -b 50
    """
    console.print(
        "\n[bold cyan]🌍 Translation Agent - Batch Processing[/bold cyan]\n")

    # Show configuration
    config_table = Table(show_header=False, box=None)
    config_table.add_column("Setting", style="cyan")
    config_table.add_column("Value", style="white")

    lang_display = {
        'ru': 'Russian 🇷🇺',
        'he': 'Hebrew 🇮🇱',
        'both': 'Russian 🇷🇺 + Hebrew 🇮🇱'
    }

    config_table.add_row("Language", lang_display.get(language, language))
    config_table.add_row("Batch Size", str(batch_size))
    config_table.add_row(
        "Validation", "Enabled ✓" if validate else "Disabled ✗")
    config_table.add_row("Min Confidence", f"{min_confidence}%")

    console.print(config_table)
    console.print()

    # Get agent
    agent = get_translation_agent()

    # Show current stats
    current_stats = agent.get_translation_stats()

    console.print("[dim]Current database:[/dim]")
    console.print(f"[dim]  Total terms: {current_stats['total_terms']}[/dim]")
    console.print(
        f"[dim]  Needs Russian: {current_stats['needs_russian']}[/dim]")
    console.print(
        f"[dim]  Needs Hebrew: {current_stats['needs_hebrew']}[/dim]")
    console.print()

    # Run with progress
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        BarColumn(),
        console=console
    ) as progress:
        task = progress.add_task("Translating...", total=None)

        result = agent.translate_batch(
            language=language,
            batch_size=batch_size,
            validate=validate,
            min_confidence=min_confidence
        )

        progress.update(task, completed=True)

    # Show results
    stats = result['stats']

    console.print("\n[bold green]✓ Translation Complete![/bold green]\n")

    # Results table
    results_table = Table(title="Results", show_header=True)
    results_table.add_column("Metric", style="cyan", width=30)
    results_table.add_column("Value", style="green")

    results_table.add_row("Duration", f"{stats['duration_seconds']}s")
    results_table.add_row("Translations Created",
                          str(stats['translations_created']))
    results_table.add_row("Translations Validated",
                          str(stats['translations_validated']))
    results_table.add_row("Terms Completed", str(stats['terms_completed']))
    results_table.add_row("Failed", str(stats['items_failed']))

    if validate:
        results_table.add_row("Validation Searches",
                              str(stats['validation_searches']))

    console.print(results_table)

    # Show updated stats
    new_stats = agent.get_translation_stats()

    console.print("\n[cyan]Updated database:[/cyan]")
    console.print(
        f"  Complete terms: {new_stats['complete_terms']} ({new_stats['completion_percentage']}%)")
    console.print(f"  Has Russian: {new_stats['has_russian']}")
    console.print(f"  Has Hebrew: {new_stats['has_hebrew']}")

    # API usage
    console.print(
        f"\n[dim]Gemini tokens used this session: {stats['gemini_tokens_used']}[/dim]")
    console.print(
        f"[dim]Total Gemini tokens: {new_stats['gemini_tokens_used']}[/dim]")

    console.print()


@click.command('translate-term')
@click.argument('term')
@click.option('--language', '-l',
              type=click.Choice(['ru', 'he', 'both'], case_sensitive=False),
              default='both',
              help='Target language(s)')
@click.option('--validate/--no-validate', default=True, help='Validate with web search')
def translate_term(term, language, validate):
    """
    Translate a specific term.

    Examples:

        cooklingo translate-term "sauté"
        cooklingo translate-term "julienne" -l ru
    """
    console.print(f"\n[bold cyan]🌍 Translating Term: {term}[/bold cyan]\n")

    agent = get_translation_agent()

    # Translate
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        task = progress.add_task("Translating...", total=None)

        results = agent.translate_specific_term(term, language, validate)

        progress.update(task, completed=True)

    console.print()

    # Display results
    for lang, result in results.items():
        lang_name = {'ru': 'Russian 🇷🇺', 'he': 'Hebrew 🇮🇱'}.get(lang, lang)

        if result.get('success'):
            trans = result['translation']

            panel_content = f"""[cyan]Translation:[/cyan] {trans['primary_translation']}
[cyan]Confidence:[/cyan] {trans['confidence']}%"""

            if trans.get('alternatives'):
                panel_content += f"\n[cyan]Alternatives:[/cyan] {', '.join(trans['alternatives'])}"

            if trans.get('validated'):
                panel_content += "\n[green]✓ Validated via web search[/green]"

            console.print(Panel(
                panel_content,
                title=lang_name,
                border_style="green"
            ))
        else:
            error = result.get('error', 'Unknown error')
            console.print(Panel(
                f"[red]{error}[/red]",
                title=lang_name,
                border_style="red"
            ))

        console.print()
