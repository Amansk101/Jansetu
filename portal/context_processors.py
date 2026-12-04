from django.utils.translation import gettext_lazy as _


def unread_notifications(request):
    if request.user.is_authenticated:
        qs = request.user.notifications.order_by('-created_at')
        return {
            'unread_count': qs.filter(read=False).count(),
            'recent_notifications': list(qs[:5]),
        }
    return {'unread_count': 0, 'recent_notifications': []}


# Friendly breadcrumb labels keyed by URL name. Used by base.html so every
# page shows an accurate crumb without per-template blocks.
PAGE_LABELS = {
    'dashboard': _('Dashboard'),
    'departments': _('Departments'),
    'department_detail': _('Department'),
    'service_detail': _('Service'),
    'new_application': _('New application'),
    'application_history': _('Application history'),
    'application_detail': _('Application detail'),
    'acknowledgement': _('Acknowledgement'),
    'certificate': _('Certificate'),
    'assistant': _('AI Assistant'),
    'documents_hub': _('Documents'),
    'eligibility_hub': _('Eligibility'),
    'compensation_hub': _('Compensation'),
    'notifications': _('Notifications'),
    'profile': _('Profile'),
    'password_change': _('Change password'),
    'force_password_change': _('Change password'),
    'reports': _('Reports'),
    'analytics': _('Analytics'),
    'manage_departments': _('Departments'),
    'manage_services': _('Services'),
    'manage_templates': _('Certificates'),
    'manage_schemes': _('Schemes'),
    'manage_rules': _('Eligibility rules'),
    'manage_rates': _('Compensation rates'),
    'manage_accounts': _('Accounts'),
    'send_direct_email': _('Send email'),
    'manage_email_templates': _('Email templates'),
    'audit_logs': _('Audit logs'),
    'email_log': _('Notification log'),
    'verify_certificate_form': _('Verify certificate'),
    'verify_certificate': _('Verify certificate'),
}


def current_page(request):
    match = getattr(request, 'resolver_match', None)
    name = getattr(match, 'url_name', None)
    return {'nav_label': PAGE_LABELS.get(name)}



def officer_permissions(request):
    """Expose the signed-in officer's allowed modules so the sidebar can hide
    links they are not permitted to open. Server-side checks remain the source
    of truth; this only keeps the navigation honest."""
    from .models import MODULES
    from .permissions import officer_modules
    user = getattr(request, 'user', None)
    if user is not None and user.is_authenticated and user.role == 'officer':
        return {'allowed_modules': officer_modules(user), 'module_choices': list(MODULES)}
    return {'allowed_modules': None, 'module_choices': list(MODULES)}
