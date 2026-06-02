from datetime import date
from decimal import Decimal

from dateutil.relativedelta import relativedelta
from django.core.management.base import BaseCommand

from core.models import AuditEvent, BankConnection, BankTransaction, KycApplication, ScoringResult, User
from core.scoring import compute_score


DEMO_PASSWORD = "DemoPass123!"


class Command(BaseCommand):
    help = "Create deterministic demo users for local training."

    def handle(self, *args, **options):
        AuditEvent.objects.all().delete()
        for email in ["verified@example.com", "pending@example.com", "rejected@example.com"]:
            User.objects.filter(email=email).delete()

        verified = self.create_user("verified@example.com", KycApplication.Status.VERIFIED)
        self.create_score(
            verified,
            [
                ("Salary", "3200.00", "income"),
                ("Rent", "-1050.00", "housing"),
                ("Living costs", "-600.00", "expenses"),
            ],
        )
        self.create_user("pending@example.com", KycApplication.Status.PENDING)
        rejected = self.create_user(
            "rejected@example.com",
            KycApplication.Status.REJECTED,
            rejection_reason="Document has expired.",
        )
        self.create_score(
            rejected,
            [
                ("Income", "700.00", "income"),
                ("Rent", "-650.00", "housing"),
                ("Living costs", "-300.00", "expenses"),
            ],
        )

        self.stdout.write(self.style.SUCCESS("Demo users created:"))
        for email in ["verified@example.com", "pending@example.com", "rejected@example.com"]:
            self.stdout.write(f"  {email} / {DEMO_PASSWORD}")

    def create_user(self, email, application_status, rejection_reason=""):
        user = User.objects.create_user(email=email, password=DEMO_PASSWORD)
        KycApplication.objects.create(
            user=user,
            status=application_status,
            rejection_reason=rejection_reason,
        )
        return user

    def create_score(self, user, templates):
        connection = BankConnection.objects.create(user=user, provider="Demo Bank")
        transactions = []
        today = date.today()
        for months_ago in range(3):
            month_date = today - relativedelta(months=months_ago)
            for day, (description, amount, category) in enumerate(templates, start=1):
                transactions.append(
                    BankTransaction(
                        connection=connection,
                        date=month_date.replace(day=day * 5),
                        amount=Decimal(amount),
                        description=description,
                        category=category,
                    )
                )
        BankTransaction.objects.bulk_create(transactions)
        ScoringResult.objects.create(user=user, **compute_score(transactions))
