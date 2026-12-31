from decimal import Decimal
from io import BytesIO
import os

from django.conf import settings
from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from PIL import Image, ImageDraw, ImageFont

from portal.models import (
    Application, ApplicationAssignment, ApplicationField, ApplicationStatusHistory,
    ApplicationDocument, AuditLog, Department, EligibilityRule, GovernmentService,
    Notification, Officer, Scheme, ServiceDocumentRequirement, User,
)
from portal.services import assess_eligibility, process_document


DEMO_LIMIT = Decimal('250000')
DEMO_CITIZENS = [
    ('Asha', 'Patil'), ('Neel', 'Naik'), ('Tara', 'Kamat'),
    ('Kabir', 'Raut'), ('Ira', 'Dessai'), ('Rohan', 'Gaonkar'),
    ('Maya', 'Fernandes'), ('Dev', 'Shirodkar'), ('Nina', 'Prabhu'),
]

OFFICER_CONFIG = [
    {
        'username': 'demo-officer1', 'email': 'officer1@example.test',
        'name': ('Aarav', 'Naik'), 'designation': 'Revenue Officer', 'code': 'REV',
        'department': ('Revenue Administration', 'REV', 'Revenue services (hackathon demo).'),
        'service': 'Hackathon Demo Revenue Support', 'category': Application.Category.REVENUE,
        'documents': [
            'Identity proof (Aadhaar / Voter ID / Passport)',
            'Address proof (ration card or electricity bill)',
        ],
        'scheme': 'Hackathon Demo - Revenue Support',
    },
    {
        'username': 'demo-officer2', 'email': 'officer2@example.test',
        'name': ('Mira', 'Kamat'), 'designation': 'Disaster Relief Officer', 'code': 'DMC',
        'department': ('Disaster Management Cell', 'DMC', 'Disaster services (hackathon demo).'),
        'service': 'Hackathon Demo Disaster Relief', 'category': Application.Category.DISASTER,
        'documents': [
            'Identity proof (Aadhaar / Voter ID)',
            'Loss or damage estimate or panchnama (if available)',
        ],
        'scheme': 'Hackathon Demo - Disaster Relief',
    },
    {
        'username': 'demo-officer3', 'email': 'officer3@example.test',
        'name': ('Dev', 'Fernandes'), 'designation': 'Welfare Scheme Officer', 'code': 'WEL',
        'department': ('Welfare & Schemes Desk', 'WEL', 'Welfare services (hackathon demo).'),
        'service': 'Hackathon Demo Community Grant', 'category': Application.Category.WELFARE,
        'documents': [
            'Identity proof (Aadhaar / Voter ID / Passport)',
            'Income certificate or self-declaration of household income',
        ],
        'scheme': 'Hackathon Demo - Community Grant',
    },
]


class Command(BaseCommand):
    help = 'Reset synthetic hackathon walkthrough cases to three clear scenarios per demo officer.'

    def handle(self, *args, **opts):
        allow_production_seed = os.environ.get('SEED_HACKATHON_DEMO', '').lower() == 'true'
        if not settings.DEBUG and not allow_production_seed:
            raise CommandError('Production demo seeding requires SEED_HACKATHON_DEMO=true.')

        if settings.DEBUG:
            admin = self._seed_admin()
        else:
            admin = User.objects.filter(role=User.Role.ADMIN, is_active=True).order_by('id').first()
            if admin is None:
                raise CommandError('Create the production Collector account before seeding demo cases.')
        self._seed_demo_collector()
        departments, officers, services, schemes = {}, [], [], []
        for config in OFFICER_CONFIG:
            name, code, description = config['department']
            department, _ = Department.objects.update_or_create(
                code=code, defaults={'name': name, 'description': description},
            )
            departments[code] = department
            first_name, last_name = config['name']
            officer, _ = User.objects.update_or_create(
                username=config['username'],
                defaults={
                    'first_name': first_name, 'last_name': last_name,
                    'email': config['email'], 'district': 'South Goa (Demo)',
                    'role': User.Role.OFFICER, 'is_active': True,
                    'email_verified': True, 'must_change_password': False,
                },
            )
            officer.set_password('DemoOfficer!2026')
            officer.save()
            profile, _ = Officer.objects.get_or_create(user=officer)
            profile.department = department
            profile.designation = config['designation']
            profile.allowed_modules = []
            profile.allowed_categories = []
            profile.save()
            officers.append(officer)

            service, _ = GovernmentService.objects.update_or_create(
                department=department, name=config['service'],
                defaults={
                    'category': config['category'], 'active': True,
                    'description': 'Synthetic walkthrough service created for the local hackathon demo.',
                    'eligibility': 'Demo-only rule: reported annual household income must be at or below Rs 250,000 and two supporting files must pass OCR. Not an official government criterion.',
                    'instructions': 'Use the three pre-seeded citizen applications to demonstrate the review flow.',
                    'processing_time': 'Demo walkthrough', 'fee': 'Demo only',
                },
            )
            services.append(service)
            for stale in service.requirements.exclude(name__in=config['documents']):
                stale.delete()
            for index, document_name in enumerate(config['documents'], start=1):
                ServiceDocumentRequirement.objects.update_or_create(
                    service=service, name=document_name,
                    defaults={'required': True, 'active': True, 'order': index},
                )

            scheme, _ = Scheme.objects.update_or_create(
                name=config['scheme'],
                defaults={
                    'category': config['category'], 'income_limit': DEMO_LIMIT,
                    'description': 'SYNTHETIC HACKATHON DEMO ONLY. The income cap is illustrative and is not a real government scheme rule.',
                    'required_documents': ', '.join(config['documents']), 'active': True,
                },
            )
            schemes.append(scheme)
            EligibilityRule.objects.update_or_create(
                scheme=scheme, name='Two readable supporting documents',
                defaults={'field_name': 'documents', 'operator': EligibilityRule.Operator.REQUIRED, 'threshold': '', 'active': True},
            )
            EligibilityRule.objects.update_or_create(
                scheme=scheme, name='Demo household income limit',
                defaults={'field_name': 'income', 'operator': EligibilityRule.Operator.LTE, 'threshold': str(DEMO_LIMIT), 'active': True},
            )

        citizens = []
        for index, (first_name, last_name) in enumerate(DEMO_CITIZENS, start=1):
            citizen, _ = User.objects.update_or_create(
                username=f'demo-citizen{index}',
                defaults={
                    'first_name': first_name, 'last_name': last_name,
                    'email': f'citizen{index}@example.test', 'district': 'South Goa (Demo)',
                    'role': User.Role.CITIZEN, 'is_active': True,
                    'email_verified': True, 'must_change_password': False,
                },
            )
            citizen.set_password('DemoCitizen!2026')
            citizen.save()
            citizens.append(citizen)

        # Only demo-account applications are reset. Citizen-owned applications
        # (including real/local uploads) outside these synthetic logins remain untouched.
        old_apps = Application.objects.filter(citizen__username__in=[u.username for u in citizens]).distinct()
        for app in old_apps:
            for document in app.documents.all():
                if document.original_name.startswith('demo-synthetic-') and document.file:
                    document.file.delete(save=False)
            app.delete()

        scenarios = [
            ('missing', 'Documents not uploaded', None, Application.Status.MORE_INFO),
            ('ineligible', 'Documents uploaded; demo rule not met', Decimal('320000'), Application.Status.REVIEW),
            ('eligible', 'Documents uploaded; demo rule met', Decimal('180000'), Application.Status.REVIEW),
        ]
        created_cases = []
        for officer_index, config in enumerate(OFFICER_CONFIG):
            officer = officers[officer_index]
            department = departments[config['code']]
            service = services[officer_index]
            scheme = schemes[officer_index]
            for scenario_index, (scenario, title, income, app_status) in enumerate(scenarios):
                citizen = citizens[officer_index * 3 + scenario_index]
                description = f'Hackathon demo: {config["service"]} — {title}.'
                application = Application.objects.create(
                    citizen=citizen, assigned_officer=officer,
                    department=department, service=service, scheme=scheme,
                    category=config['category'], description=description,
                    status=app_status, income=income,
                    form_data={
                        'demo_only': True, 'scenario': scenario,
                        'annual_household_income': str(income) if income is not None else '',
                    },
                )
                ApplicationAssignment.objects.create(
                    application=application, officer=officer, assigned_by=admin,
                    note='Assigned automatically by the local hackathon demo seeder.',
                )
                ApplicationField.objects.create(
                    application=application, label='Demo scenario', value=title, order=1,
                )
                ApplicationField.objects.create(
                    application=application, label='Reported annual household income',
                    value='Not provided' if income is None else f'Rs {income:,.0f}', order=2,
                )
                history = [
                    (Application.Status.SUBMITTED, 'Citizen demo account submitted this synthetic application.'),
                ]
                if scenario == 'missing':
                    history.append((Application.Status.MORE_INFO, 'No supporting documents uploaded; AI cannot assess eligibility until files are provided.'))
                else:
                    for state, note in [
                        (Application.Status.PROCESSING, 'Two synthetic supporting files received; OCR started.'),
                        (Application.Status.VERIFICATION, 'OCR completed for both supporting files; demo eligibility rule evaluated.'),
                        (Application.Status.REVIEW, 'Assigned officer must verify the documents and make any official decision.'),
                    ]:
                        history.append((state, note))
                for state, remark in history:
                    ApplicationStatusHistory.objects.create(
                        application=application, status=state,
                        actor=citizen if state == Application.Status.SUBMITTED else officer,
                        remark=remark,
                    )

                if scenario != 'missing':
                    for doc_index, document_name in enumerate(config['documents'], start=1):
                        self._seed_ocr_document(application, citizen, doc_index, document_name, income)

                assessment = assess_eligibility(application)
                Notification.objects.create(
                    recipient=officer, application=application,
                    message=f'New hackathon demo case assigned: {application.public_id}.',
                )
                Notification.objects.create(
                    recipient=citizen, application=application,
                    message=f'Your synthetic hackathon demo application {application.public_id} was submitted.',
                )
                AuditLog.objects.create(
                    actor=admin, application=application, action='demo_seed',
                    detail=f'{scenario}: {assessment.outcome}; synthetic hackathon walkthrough case.',
                )
                created_cases.append((config['designation'], scenario, application.public_id, assessment.outcome))

        self.stdout.write(self.style.SUCCESS(
            'Hackathon demo refreshed: 9 applications total, 3 assigned to each demo officer. '
            'Uploaded synthetic documents were sent through the configured OCR pipeline.'
        ))
        for designation, scenario, public_id, outcome in created_cases:
            self.stdout.write(f'  {designation}: {scenario} -> {public_id} ({outcome})')

    def _seed_admin(self):
        admin = User.objects.filter(username='admin').first()
        if admin is None:
            admin = User.objects.filter(role=User.Role.ADMIN).order_by('id').first()
        if admin is None:
            admin = User(username='admin')
        admin.username = 'admin'
        admin.role = User.Role.ADMIN
        admin.is_staff = True
        admin.is_superuser = True
        admin.is_active = True
        admin.email_verified = True
        admin.must_change_password = False
        admin.email = settings.COLLECTOR_EMAIL or admin.email or 'admin@example.test'
        admin.set_password('admin123')
        admin.save()
        return admin

    def _seed_demo_collector(self):
        """Create a separate, clearly named Collector account for the hosted demo."""
        collector, _ = User.objects.update_or_create(
            username='demo-collector',
            defaults={
                'first_name': 'Demo', 'last_name': 'Collector',
                'email': 'collector-demo@example.test',
                'district': 'South Goa (Demo)', 'role': User.Role.ADMIN,
                'is_staff': True, 'is_superuser': False, 'is_active': True,
                'email_verified': True, 'must_change_password': False,
            },
        )
        collector.set_password('DemoCollector!2026')
        collector.save()
        return collector

    def _seed_ocr_document(self, application, citizen, index, document_name, income):
        """Create clearly fake text evidence and require a real OCR pass."""
        filename = f'demo-synthetic-{application.public_id.lower()}-{index}.png'
        image = Image.new('RGB', (1600, 1000), '#ffffff')
        draw = ImageDraw.Draw(image)
        try:
            title_font = ImageFont.truetype('arial.ttf', 42)
            body_font = ImageFont.truetype('arial.ttf', 35)
        except OSError:
            title_font = ImageFont.load_default(size=42)
            body_font = ImageFont.load_default(size=35)
        draw.rectangle((24, 24, 1576, 976), outline='#123c56', width=5)
        draw.text((70, 60), 'JAN SUTRA HACKATHON DEMO', fill='#123c56', font=title_font)
        draw.text((70, 125), 'SYNTHETIC SAMPLE - NOT AN OFFICIAL DOCUMENT', fill='#b3261e', font=body_font)
        fields = [
            f'Document Type: {document_name}',
            f'Applicant Name: {citizen.get_full_name()}',
            f'Document Number: DEMO-{application.public_id[-4:]}-{index:02d}',
            'Address: Demo Village, South Goa',
            f'Annual Income: Rs {income:,.0f}',
            'Document Date: 15 Dec 2026',
        ]
        y = 225
        for line in fields:
            draw.text((80, y), line, fill='#111827', font=body_font)
            y += 105
        buffer = BytesIO()
        image.save(buffer, format='PNG')
        document = ApplicationDocument(
            application=application, original_name=filename,
            doc_type=document_name, content_type='image/png',
        )
        document.file.save(filename, ContentFile(buffer.getvalue()), save=True)
        process_document(document)
