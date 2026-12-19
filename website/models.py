from django.db import models
from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.utils.text import Truncator, slugify


class TeamMember(models.Model):
    name = models.CharField(max_length=100)
    title = models.CharField(max_length=100)
    description = models.TextField()
    image = models.ImageField(upload_to='team/')
    hourly_rate = models.DecimalField(max_digits=6, decimal_places=2, help_text="Hourly rate in USD")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @property
    def truncated_description(self):
        return Truncator(self.description).words(15, truncate='...')

    def formatted_hourly_rate(self):
        return int(self.hourly_rate)

    def __str__(self):
        return self.name


class PortfolioProject(models.Model):
    CATEGORY_CHOICES = [
        ('client_work', 'Client Work'),
        ('internal_product', 'Our Products'),
        ('open_source', 'Open Source'),
        ('research', 'Research'),
    ]

    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    client_name = models.CharField(max_length=200, blank=True)
    short_description = models.CharField(max_length=300, help_text="One-liner for card display")
    full_description = models.TextField(blank=True, help_text="Full project description for detail page")
    hero_image = models.ImageField(upload_to='portfolio/', blank=True)
    thumbnail_image = models.ImageField(upload_to='portfolio/thumbs/', blank=True)
    demo_url = models.URLField(blank=True)
    repo_url = models.URLField(blank=True)
    tech_tags = models.CharField(max_length=500, blank=True, help_text="Comma-separated: React, Django, FastAPI")
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='client_work')
    featured = models.BooleanField(default=False, help_text="Show on homepage")
    sort_order = models.IntegerField(default=0, help_text="Lower = appears first")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sort_order', '-created_at']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def get_tech_list(self):
        return [t.strip() for t in self.tech_tags.split(',') if t.strip()]

    def __str__(self):
        return self.title


class CaseStudy(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    project = models.OneToOneField(PortfolioProject, on_delete=models.CASCADE, related_name='case_study')
    problem_text = models.TextField(help_text="What was the problem?")
    solution_text = models.TextField(help_text="What did we build?")
    result_text = models.TextField(help_text="What was the outcome?")
    hero_image = models.ImageField(upload_to='case_studies/', blank=True)
    client_quote = models.TextField(blank=True)
    client_name = models.CharField(max_length=100, blank=True)
    client_title = models.CharField(max_length=200, blank=True)
    metrics = models.JSONField(blank=True, default=dict, help_text='e.g. {"cost_saved": "40%", "time": "2 weeks"}')
    featured = models.BooleanField(default=False)
    sort_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sort_order', '-created_at']
        verbose_name_plural = 'Case studies'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title


class Testimonial(models.Model):
    PLACEMENT_CHOICES = [
        ('hero', 'Hero (top of homepage, row layout)'),
        ('homepage', 'Homepage (below hero)'),
        ('wall', 'Badge Wall page'),
        ('page', 'Specific project page only'),
        ('levelup', 'LevelUp page, and under the LevelUp link on the homepage'),
    ]
    LAYOUT_CHOICES = [
        ('row', 'Row (horizontal rectangle — good for stacking)'),
        ('card', 'Card (vertical — good for standalone)'),
    ]

    person_name = models.CharField(max_length=100)
    person_title = models.CharField(max_length=200, blank=True)
    person_image = models.ImageField(upload_to='testimonials/', blank=True)
    quote_text = models.TextField()
    linked_claim_id = models.CharField(max_length=50, blank=True, help_text="LinkedTrust claim ID for badge embed")
    has_video = models.BooleanField(default=False)
    project = models.ForeignKey(PortfolioProject, on_delete=models.SET_NULL, null=True, blank=True, related_name='testimonials')
    featured = models.BooleanField(default=False, help_text="Show on homepage")
    placement = models.CharField(max_length=20, choices=PLACEMENT_CHOICES, default='homepage', help_text="Where this badge appears on the site")
    badge_layout = models.CharField(max_length=10, choices=LAYOUT_CHOICES, default='row', help_text="Badge display layout")
    badge_theme = models.CharField(max_length=10, choices=[('dark', 'Dark'), ('light', 'Light')], default='dark', help_text="Badge color theme")
    sort_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sort_order', '-created_at']

    def __str__(self):
        return f"{self.person_name} — {self.person_title}"


class EcosystemItem(models.Model):
    """An app, spec, paper, or tool in the LinkedClaims ecosystem.
    Shown on the /linkedclaims/ page as cards with screenshots."""
    STATUS_CHOICES = [
        ('live', 'Live'),
        ('active', 'Active'),
        ('beta', 'Beta'),
        ('coming', 'Coming Soon'),
    ]

    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    short_description = models.CharField(max_length=300, help_text="One-liner for card display")
    screenshot = models.ImageField(upload_to='ecosystem/', blank=True)
    live_url = models.URLField(blank=True, help_text="Link to the live site/doc/paper")
    repo_url = models.URLField(blank=True, help_text="GitHub repo if open source")
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='live')
    sort_order = models.IntegerField(default=0, help_text="Lower = appears first")

    class Meta:
        ordering = ['sort_order']
        verbose_name = 'Ecosystem item'
        verbose_name_plural = 'Ecosystem items'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class ServicePackage(models.Model):
    title = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True, blank=True)
    icon = models.CharField(max_length=50, blank=True, help_text="Emoji or icon class")
    short_description = models.CharField(max_length=300, help_text="One-liner for card display")
    full_description = models.TextField(blank=True, help_text="Full description for detail page")
    price_range = models.CharField(max_length=100, blank=True, help_text='e.g. "$1.5K-3K"')
    example_projects = models.ManyToManyField(PortfolioProject, blank=True, related_name='service_packages')
    sort_order = models.IntegerField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['sort_order']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.title)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.title

    def get_icon_class(self):
        """Map stored icon values (emoji or FA class) to valid FontAwesome class."""
        ICON_MAP = {
            '\u2699': 'fa-solid fa-gear',         # ⚙
            '\U0001F916': 'fa-solid fa-robot',    # 🤖
            '\U0001F393': 'fa-solid fa-graduation-cap',  # 🎓
            '\U0001F680': 'fa-solid fa-rocket',    # 🚀
            '\U0001F465': 'fa-solid fa-users',    # 👥
            '\U0001F50D': 'fa-solid fa-magnifying-glass',  # 🔍
            'fa-server': 'fa-solid fa-server',
            'fa-brain': 'fa-solid fa-brain',
            'fa-certificate': 'fa-solid fa-certificate',
            'fa-rocket': 'fa-solid fa-rocket',
            'fa-users': 'fa-solid fa-users',
            'fa-magnifying-glass': 'fa-solid fa-magnifying-glass',
            'fa-globe': 'fa-solid fa-globe',
        }
        return ICON_MAP.get(self.icon, 'fa-solid fa-wrench')


class ContactInquiry(models.Model):
    # LEGACY — do not edit. Changing these triggers a migration.
    # The real subject choices are defined in forms.py (SUBJECT_CHOICES).
    SUBJECT_CHOICES = [
        ('consulting', 'Consulting'),
        ('intern_placement', 'Intern Placement'),
        ('site_issue', 'Site Issue'),
        ('developer', 'Developer question'),
        ('other', 'Other'),
    ]

    name = models.CharField(max_length=150, blank=True)
    email = models.EmailField()
    subject = models.CharField(max_length=30, choices=SUBJECT_CHOICES, default='consulting')
    message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    # Triage + outreach tracking. Archived rows are spam/dupes moved out of the
    # working list but kept for review (never deleted). Contacted marks that
    # someone replied to a real inquiry, so the whole team can see the state.
    archived = models.BooleanField(default=False, db_index=True)
    contacted = models.BooleanField(default=False)
    contacted_at = models.DateTimeField(null=True, blank=True)
    contacted_by = models.CharField(max_length=100, blank=True)
    # Triage verdict: lead / jobseeker / other / spam / dupe / test, or '' when
    # not yet reviewed. Set by the seed_inquiry_triage command and the console.
    VERDICT_CHOICES = [
        ('lead', 'Lead'), ('jobseeker', 'Job seeker'), ('other', 'Review'),
        ('spam', 'Spam'), ('dupe', 'Duplicate'), ('test', 'Test'),
    ]
    verdict = models.CharField(max_length=20, blank=True, default='', db_index=True)
    # Local cache of the 'contacted' LinkedClaim id, when claim publishing is on.
    contacted_claim_id = models.CharField(max_length=64, blank=True, default='')

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Contact inquiries'

    def __str__(self):
        return f"{self.email} — {self.get_subject_display()} ({self.created_at:%Y-%m-%d})"

class EarnedgovCommitment(models.Model):
    """Moderation ledger for the earnedgov wall (the claim content itself
    lives on LinkedTrust; this only decides visibility).

    Claims with no row here are grandfathered as visible (pre-feature claims).
    Invited commitments are auto-approved; walk-ups start pending so spammers
    never reach the wall. 'hidden' also covers the rare "please don't list me".
    """
    STATUS_CHOICES = [
        ('approved', 'Approved (on the wall)'),
        ('pending', 'Pending review'),
        ('hidden', 'Hidden'),
    ]
    claim_id = models.IntegerField(unique=True)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default='pending')
    invited = models.BooleanField(default=False)
    inviter = models.CharField(max_length=100, blank=True)
    person_name = models.CharField(max_length=200, blank=True)
    role = models.CharField(max_length=30, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"claim {self.claim_id} — {self.person_name} ({self.status})"


class LevelUpAccessCode(models.Model):
    """Free-entry codes for the LevelUp workshop. One is handed to each
    channel/partner; a valid code makes the registration free regardless of
    the tier the attendee picked. Case-insensitive on lookup."""
    code = models.CharField(max_length=40, unique=True)
    label = models.CharField(max_length=120, blank=True, help_text="Who this code was given to")
    active = models.BooleanField(default=True)
    max_uses = models.PositiveIntegerField(default=0, help_text="0 = unlimited")
    uses = models.PositiveIntegerField(default=0, editable=False)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, editable=False,
                                   on_delete=models.SET_NULL, related_name='levelup_codes_created')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'LevelUp access code'

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    @property
    def usable(self):
        return self.active and (self.max_uses == 0 or self.uses < self.max_uses)

    def __str__(self):
        return f"{self.code} ({self.label or 'no label'})"


class LevelUpRegistration(models.Model):
    """One sign-up for LevelUp. A registrant may take either sitting or both;
    every sitting runs 7 to 9am PT."""
    SESSION_CHOICES = [
        ('sep16', 'Wednesday, September 16, 2026'),
        ('oct21', 'Wednesday, October 21, 2026'),
        ('nov18', 'Wednesday, November 18, 2026'),
        ('feb17', 'Wednesday, February 17, 2027'),
    ]

    HELP_CHOICES = [
        ('gtm', 'Go to market'),
        ('ux', 'User experience'),
        ('deploy', 'Deployment, infrastructure and DevOps'),
        ('scale', 'Reliability and scalability'),
        ('other', 'Something else'),
    ]
    TIER_CHOICES = [
        ('paid', '$49'),
        # Retired tiers, kept so earlier registrations still read correctly.
        ('free_nonprofit', 'Nonprofit: free (retired)'),
        ('free_small', 'Solopreneur: free (retired)'),
    ]
    PAYMENT_CHOICES = [
        ('free', 'Free'),
        ('pending', 'Payment pending'),
        ('paid', 'Paid'),
    ]

    name = models.CharField(max_length=150)
    email = models.EmailField()
    organization = models.CharField(max_length=200, help_text="Company, project or idea name")
    session = models.CharField(max_length=40, default='sep16',
                               help_text="Comma-separated keys from SESSION_CHOICES")
    link = models.URLField(blank=True, help_text="Site, deck, repo or doc they want us to look at")
    attachment = models.FileField(
        upload_to='levelup/%Y/%m/',
        blank=True,
        validators=[FileExtensionValidator([
            'pdf', 'doc', 'docx', 'ppt', 'pptx', 'txt', 'md',
            'png', 'jpg', 'jpeg', 'webp', 'zip',
        ])],
        help_text="Optional document, deck, screenshot, or project artifact",
    )
    help_with = models.CharField(max_length=200, blank=True, help_text="Comma-separated keys from HELP_CHOICES")
    help_with_other = models.CharField(max_length=200, blank=True, help_text="Free text when they pick Something else")
    goal = models.TextField(blank=True, help_text="What they want to walk out with (question retired 2026-09)")
    wants_checkin = models.BooleanField(default=False, help_text="Asked for a 1-1 before the workshop")
    heard_from = models.CharField(max_length=200, blank=True, help_text="Where they heard about LevelUp")
    tier = models.CharField(max_length=20, choices=TIER_CHOICES, default='paid')
    access_code = models.ForeignKey(LevelUpAccessCode, null=True, blank=True, on_delete=models.SET_NULL)
    payment_status = models.CharField(max_length=10, choices=PAYMENT_CHOICES, default='free')
    stripe_reference = models.CharField(max_length=120, blank=True)
    invited = models.BooleanField(default=False, help_text="Private workshop link and updated calendar invitation sent")
    team_notified = models.BooleanField(default=False, help_text="Notification to the team inbox left the server")
    attendee_notified = models.BooleanField(default=False, help_text="Confirmation to the registrant left the server")
    access_sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'LevelUp registration'

    def help_with_labels(self):
        lookup = dict(self.HELP_CHOICES)
        labels = []
        for key in self.help_with.split(','):
            if key not in lookup:
                continue
            if key == 'other' and self.help_with_other:
                labels.append(self.help_with_other)
            else:
                labels.append(lookup[key])
        return labels

    def session_keys(self):
        picked = {k.strip() for k in self.session.split(',') if k.strip()}
        return [k for k, _ in self.SESSION_CHOICES if k in picked]

    def session_labels(self):
        lookup = dict(self.SESSION_CHOICES)
        return [lookup[k] for k in self.session_keys()]

    @property
    def is_free(self):
        return self.payment_status == 'free'

    def __str__(self):
        return f"{self.name} <{self.email}> — {self.organization}"


# --- Auto-archive obvious spam the moment a contact inquiry arrives ---
# Rules only (no network), so the public contact form never slows or fails on
# this. Uncertain submissions stay unreviewed for the console button / a human.
from django.db.models.signals import post_save
from django.dispatch import receiver


@receiver(post_save, sender=ContactInquiry)
def _auto_classify_inquiry(sender, instance, created, **kwargs):
    if not created or instance.verdict:
        return
    try:
        from .classify import spam_by_rules
        if spam_by_rules(instance.name, instance.message):
            # queryset.update avoids re-firing this signal
            ContactInquiry.objects.filter(pk=instance.pk).update(verdict='spam', archived=True)
    except Exception:
        pass
