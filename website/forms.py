from django import forms
from django.db import models
from .models import ContactInquiry


SUBJECT_CHOICES = [
    ('consulting', 'Consulting'),
    ('cloud_exit', 'Get Off the Cloud'),
    ('intern_placement', 'Intern Placement'),
    ('site_issue', 'Site Issue'),
    ('developer', 'Developer question'),
    ('storykit', 'Story Kit updates'),
    ('other', 'Other'),
]


class ContactForm(forms.ModelForm):
    subject = forms.ChoiceField(choices=SUBJECT_CHOICES)

    class Meta:
        model = ContactInquiry
        fields = ['email', 'name', 'subject', 'message']
        widgets = {
            'email': forms.EmailInput(attrs={
                'placeholder': 'you@example.com',
                'required': True,
                'autocomplete': 'email',
            }),
            'name': forms.TextInput(attrs={
                'placeholder': 'Your name',
                'autocomplete': 'name',
            }),
            'message': forms.Textarea(attrs={
                'placeholder': 'Tell us about your project, question, or idea...',
                'rows': 5,
            }),
        }


from .models import LevelUpRegistration, LevelUpAccessCode


class LevelUpRegistrationForm(forms.ModelForm):
    MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024

    help_with = forms.ChoiceField(
        choices=[('', 'Pick one, or skip this')] + LevelUpRegistration.HELP_CHOICES,
        required=False,
        label='What do you want help with?',
    )
    help_with_other = forms.CharField(
        required=False, max_length=200, label='',
        widget=forms.TextInput(attrs={'placeholder': 'What is it?', 'autocomplete': 'off'}),
    )
    session = forms.MultipleChoiceField(
        choices=LevelUpRegistration.SESSION_CHOICES,
        widget=forms.CheckboxSelectMultiple,
        label='Which sessions?',
        error_messages={'required': 'Pick at least one date.'},
    )
    tier = forms.ChoiceField(
        # The nonprofit tier is no longer offered: the page sells a $49 seat and
        # a partner code waives it. Both retired tiers stay on the model so
        # earlier registrations still read correctly.
        choices=[c for c in LevelUpRegistration.TIER_CHOICES if c[0] == 'paid'],
        widget=forms.RadioSelect,
        initial='paid',
    )
    code = forms.CharField(
        required=False, max_length=40,
        widget=forms.TextInput(attrs={'placeholder': 'Optional', 'autocomplete': 'off', 'autocapitalize': 'characters'}),
    )
    # Honeypot: real people never see or fill this.
    company_fax = forms.CharField(required=False, widget=forms.HiddenInput)
    attachment = forms.FileField(
        required=False,
        widget=forms.ClearableFileInput(attrs={
            'accept': '.pdf,.doc,.docx,.ppt,.pptx,.txt,.md,.png,.jpg,.jpeg,.webp,.zip',
        }),
    )

    class Meta:
        model = LevelUpRegistration
        fields = ['name', 'email', 'organization', 'link', 'attachment', 'help_with', 'help_with_other', 'wants_checkin', 'session', 'tier', 'heard_from']
        widgets = {
            'name': forms.TextInput(attrs={'placeholder': 'Your name', 'autocomplete': 'name', 'required': True}),
            'email': forms.EmailInput(attrs={'placeholder': 'you@example.com', 'autocomplete': 'email', 'required': True}),
            'organization': forms.TextInput(attrs={'placeholder': 'Company, project or idea', 'autocomplete': 'organization', 'required': True}),
            'link': forms.URLInput(attrs={'placeholder': 'https://', 'autocomplete': 'url'}),
            'heard_from': forms.TextInput(attrs={'placeholder': 'A friend, LinkedIn, a flyer', 'autocomplete': 'off'}),
        }
        labels = {
            'organization': 'Company or project',
            'link': 'Link to your site, deck or docs',
            'attachment': 'upload',
            'wants_checkin': 'I would like a 15-minute 1-1 check-in before the workshop',
            'tier': 'Pricing',
            'heard_from': 'Where did you hear about us?',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Offer only the sittings still on the calendar; past keys stay in
        # SESSION_CHOICES so older registrations keep their labels.
        from .views import LEVELUP_SESSIONS
        upcoming = [s['key'] for s in LEVELUP_SESSIONS]
        self.fields['session'].choices = [c for c in LevelUpRegistration.SESSION_CHOICES if c[0] in upcoming]
        self.fields['session'].initial = upcoming[:1]
        if len(upcoming) == 1:
            self.fields['session'].label = 'Session'

    def clean_company_fax(self):
        if self.cleaned_data.get('company_fax'):
            raise forms.ValidationError('Spam check failed.')
        return ''

    def clean_help_with_other(self):
        return (self.cleaned_data.get('help_with_other') or '').strip()

    def clean(self):
        cleaned = super().clean()
        # The free text belongs to the "Something else" option only.
        if cleaned.get('help_with') != 'other':
            cleaned['help_with_other'] = ''
        return cleaned

    def clean_session(self):
        keys = [k for k, _ in LevelUpRegistration.SESSION_CHOICES
                if k in self.cleaned_data['session']]
        return ','.join(keys)

    def clean_attachment(self):
        attachment = self.cleaned_data.get('attachment')
        if attachment and attachment.size > self.MAX_ATTACHMENT_BYTES:
            raise forms.ValidationError('Keep the file under 10 MB.')
        return attachment

    def clean_code(self):
        raw = (self.cleaned_data.get('code') or '').strip().upper()
        if not raw:
            return None
        try:
            code = LevelUpAccessCode.objects.get(code=raw)
        except LevelUpAccessCode.DoesNotExist:
            raise forms.ValidationError('That code is not recognised. Check it, or leave it blank.')
        if not code.usable:
            raise forms.ValidationError('That code is no longer active.')
        return code

    def save(self, commit=True):
        reg = super().save(commit=False)
        code = self.cleaned_data.get('code')
        if code:
            reg.access_code = code
            reg.payment_status = 'free'
        else:
            # The paid tier is the only one the form offers, so this is the only
            # fall-through: a seat without a code owes the $49.
            reg.payment_status = 'pending'
        if commit:
            reg.save()
            if code:
                LevelUpAccessCode.objects.filter(pk=code.pk).update(uses=models.F('uses') + 1)
        return reg
