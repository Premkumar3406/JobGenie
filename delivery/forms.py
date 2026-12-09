from django import forms


class JobApplicationForm(forms.Form):
    applicant_name = forms.CharField(max_length=100, label='Name')
    applicant_email = forms.EmailField(label='Email')
    applicant_mobile = forms.CharField(max_length=30, label='Mobile')
    applicant_address = forms.CharField(
        label='Address',
        widget=forms.Textarea(attrs={'rows': 3}),
    )
