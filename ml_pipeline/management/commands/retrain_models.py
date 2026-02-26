from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand

from ml_pipeline.train_models import train_all


class Command(BaseCommand):
    help = "Retrain all models and refresh deployed artifacts."

    def add_arguments(self, parser):
        parser.add_argument(
            "--dataset",
            default=str(Path(settings.BASE_DIR) / "mental_health_dataset.csv"),
            help="Dataset path",
        )

    def handle(self, *args, **options):
        dataset = Path(options["dataset"])
        report_df, metadata = train_all(dataset, Path(settings.ML_ARTIFACT_DIR))
        self.stdout.write(self.style.SUCCESS(f"Best model: {metadata['best_model']}"))
        self.stdout.write(self.style.SUCCESS(f"High-risk recall: {metadata['metrics']['recall_high']:.4f}"))
        self.stdout.write(self.style.SUCCESS(f"High-risk F1: {metadata['metrics']['f1_high']:.4f}"))
        self.stdout.write(self.style.SUCCESS(f"Report rows: {len(report_df)}"))
