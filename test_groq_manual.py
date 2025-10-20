"""
Manual interactive test for Groq translations.
"""

from cooklingo.services import get_groq_service
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

console = Console()


def display_translation(result):
    """Display translation result nicely."""
    if not result:
        console.print("[red]Translation failed[/red]")
        return

    table = Table(
        title=f"Translation: {result['original_term']}", show_header=False)
    table.add_column("Field", style="cyan", width=20)
    table.add_column("Value", style="white")

    table.add_row("Primary", result['primary_translation'])

    if result.get('alternatives'):
        table.add_row("Alternatives", ", ".join(result['alternatives']))

    if result.get('transliteration'):
        table.add_row("Transliteration", result['transliteration'])

    table.add_row("Confidence", f"{result['confidence']}%")

    if result.get('usage_notes'):
        table.add_row("Notes", result['usage_notes'])

    console.print("\n")
    console.print(table)


def test_term(term, definition, language):
    """Test translating a single term."""
    lang_names = {'ru': 'Russian', 'he': 'Hebrew'}

    console.print(
        f"\n[bold]Translating to {lang_names.get(language, language)}:[/bold]")
    console.print(f"[cyan]Term:[/cyan] {term}")
    if definition:
        console.print(f"[cyan]Definition:[/cyan] {definition}")
    console.print("\n[dim]Please wait...[/dim]")

    groq = get_groq_service()
    result = groq.translate_term(term, definition, language)

    display_translation(result)


def main():
    """Run interactive tests."""
    console.print(Panel.fit(
        "[bold cyan]Groq Translation Manual Test[/bold cyan]\n" +
        "Test cooking term translations interactively",
        border_style="cyan"
    ))

    # Test terms with both languages
    test_terms = [
        {
            'term': 'sauté',
            'definition': 'Cook quickly in a small amount of fat over high heat',
            'languages': ['ru', 'he']
        },
        {
            'term': 'julienne',
            'definition': 'Cut food into thin, matchstick-sized strips',
            'languages': ['ru', 'he']
        },
        {
            'term': 'braise',
            'definition': 'Cook slowly in liquid at low temperature',
            'languages': ['ru', 'he']
        }
    ]

    for term_data in test_terms:
        for language in term_data['languages']:
            test_term(
                term_data['term'],
                term_data['definition'],
                language
            )

            console.print("\n" + "-"*60)
            input("\nPress Enter to continue...")

    # Show stats
    groq = get_groq_service()
    stats = groq.get_stats()

    console.print("\n[bold green]Session Statistics:[/bold green]")
    console.print(f"  Translations: {stats['translations']}")
    console.print(f"  Tokens used: {stats['tokens_used']}")
    console.print(f"  Model: {stats['model']}\n")


if __name__ == '__main__':
    main()
