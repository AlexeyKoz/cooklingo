"""
Base agent class for CookLingo agents.
Provides common functionality for all agents.
"""

import time
from typing import Dict, Any
from datetime import datetime


class BaseAgent:
    """
    Base class for all CookLingo agents.
    Provides common functionality like logging and statistics.
    """

    def __init__(self, name: str):
        """
        Initialize base agent.

        Args:
            name: Agent name
        """
        self.name = name
        self.start_time = None
        self.end_time = None

        # Statistics
        self.stats = {
            'start_time': None,
            'end_time': None,
            'duration_seconds': 0,
            'items_processed': 0,
            'items_skipped': 0,
            'items_failed': 0,
            'success_rate': 0.0
        }

    def start(self):
        """Mark agent start time."""
        self.start_time = time.time()
        self.stats['start_time'] = datetime.now().isoformat()
        print(f"\n🤖 {self.name} started at {self.stats['start_time']}")

    def finish(self):
        """Mark agent end time and calculate duration."""
        self.end_time = time.time()
        self.stats['end_time'] = datetime.now().isoformat()

        if self.start_time:
            self.stats['duration_seconds'] = int(
                self.end_time - self.start_time)

        # Calculate success rate
        total = self.stats['items_processed'] + self.stats['items_failed']
        if total > 0:
            self.stats['success_rate'] = round(
                (self.stats['items_processed'] / total) * 100, 1
            )

        print(f"\n✓ {self.name} finished")
        print(f"  Duration: {self.stats['duration_seconds']}s")

    def log(self, message: str, level: str = 'info'):
        """
        Log a message.

        Args:
            message: Message to log
            level: Log level (info, warning, error)
        """
        prefix = {
            'info': '  ℹ',
            'warning': '  ⚠',
            'error': '  ❌'
        }.get(level, '  •')

        print(f"{prefix} {message}")

    def increment_stat(self, stat_name: str, amount: int = 1):
        """
        Increment a statistic.

        Args:
            stat_name: Name of statistic
            amount: Amount to increment
        """
        if stat_name in self.stats:
            self.stats[stat_name] += amount

    def get_stats(self) -> Dict[str, Any]:
        """
        Get agent statistics.

        Returns:
            Dictionary with statistics
        """
        return self.stats.copy()

    def reset_stats(self):
        """Reset all statistics while preserving extended keys from child classes."""
        # Store any additional keys that were added by child classes
        extra_keys = {}
        base_keys = {'start_time', 'end_time', 'duration_seconds', 'items_processed',
                     'items_skipped', 'items_failed', 'success_rate'}

        for key in self.stats:
            if key not in base_keys:
                # Preserve structure for lists and other types
                if isinstance(self.stats[key], list):
                    extra_keys[key] = []
                elif isinstance(self.stats[key], dict):
                    extra_keys[key] = {}
                else:
                    extra_keys[key] = 0

        # Reset base stats
        self.stats = {
            'start_time': None,
            'end_time': None,
            'duration_seconds': 0,
            'items_processed': 0,
            'items_skipped': 0,
            'items_failed': 0,
            'success_rate': 0.0
        }

        # Add back the extended keys
        self.stats.update(extra_keys)

        self.start_time = None
        self.end_time = None

    def print_summary(self):
        """Print agent execution summary."""
        print(f"\n{'='*60}")
        print(f"  {self.name} - Execution Summary")
        print(f"{'='*60}")

        for key, value in self.stats.items():
            if key not in ['start_time', 'end_time']:
                label = key.replace('_', ' ').title()
                print(f"  {label}: {value}")

        print(f"{'='*60}\n")
