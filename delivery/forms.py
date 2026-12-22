from django import forms
from django.core.validators import FileExtensionValidator


class JobApplicationForm(forms.Form):
    applicant_name = forms.CharField(max_length=100, label='Name')
    applicant_email = forms.EmailField(label='Email')
    applicant_mobile = forms.CharField(max_length=30, label='Mobile')
    applicant_address = forms.CharField(
        label='Address',
        widget=forms.Textarea(attrs={'rows': 3}),
    )
    resume = forms.FileField(
        label='Resume',
        validators=[FileExtensionValidator(['pdf', 'docx'])],
        allow_empty_file=False,
    )

    def clean_resume(self):
        resume = self.cleaned_data['resume']
        if resume.size > 10 * 1024 * 1024:
            raise forms.ValidationError('Resume files must be 10 MB or smaller.')
        return resume
