import secrets

from django.contrib.auth.hashers import check_password as verify_password
from django.contrib.auth.hashers import make_password
from django.core.validators import FileExtensionValidator
from django.db import models

# Create your models here.
class Customer(models.Model):
    username = models.CharField(max_length=100)
    password = models.CharField(max_length=128)
    email = models.CharField(max_length=254)
    mobile = models.CharField(max_length = 10)
    address = models.CharField(max_length = 50)

    def set_password(self, raw_password):
        self.password = make_password(raw_password)

    def check_password(self, raw_password):
        if verify_password(raw_password, self.password):
            return True
        if secrets.compare_digest(self.password, raw_password):
            self.set_password(raw_password)
            self.save(update_fields=["password"])
            return True
        return False


class JobNotification(models.Model):
    EMPLOYMENT_TYPES = (
        ('Full-Time', 'Full-Time'),
        ('Part-Time', 'Part-Time'),
        ('Internship', 'Internship'),
    )
    STATUS_CHOICES = (
        ('Active', 'Active'),
        ('Closed', 'Closed'),
    )
    job_title = models.CharField(max_length=200)
    company_name = models.CharField(max_length=200)
    job_description = models.TextField()
    job_role = models.CharField(max_length=150)
    required_skills = models.CharField(max_length=300)
    experience_required = models.CharField(max_length=100)
    job_location = models.CharField(max_length=150)
    employment_type = models.CharField(max_length=50, choices=EMPLOYMENT_TYPES, default='Full-Time')
    salary_package = models.CharField(max_length=100)
    number_of_openings = models.PositiveIntegerField(default=1)
    application_deadline = models.DateField(null=True, blank=True)
    apply_link = models.URLField(max_length=500, blank=True, default='')
    posted_date = models.DateTimeField(auto_now_add=True)
    job_status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Active')
    company_logo = models.URLField(max_length=500, blank=True, default='https://images.unsplash.com/photo-1486406146926-c627a92ad1ab?auto=format&fit=crop&w=400&q=80')
    posted_by = models.ForeignKey(Customer, on_delete=models.SET_NULL, null=True, blank=True, related_name='posted_jobs')
# Model alias
Job = JobNotification


class SavedJob(models.Model):
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='saved_jobs'
    )

    job = models.ForeignKey(
        JobNotification,
        on_delete=models.CASCADE
    )

    saved_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.customer.username} saved {self.job.job_title}"


class JobApplication(models.Model):
    customer = models.ForeignKey(
        Customer,
        on_delete=models.CASCADE,
        related_name='applications',
    )
    job = models.ForeignKey(
        JobNotification,
        on_delete=models.CASCADE,
        related_name='applications',
    )
    applicant_name = models.CharField(max_length=100, blank=True, default='')
    applicant_email = models.EmailField(max_length=254, blank=True, default='')
    applicant_mobile = models.CharField(max_length=30, blank=True, default='')
    applicant_address = models.TextField(blank=True, default='')
    resume = models.FileField(
        upload_to='resumes/%Y/%m/',
        blank=True,
        validators=[FileExtensionValidator(['pdf', 'docx'])],
    )
    applied_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=('customer', 'job'),
                name='unique_customer_job_application',
            ),
        ]

    def __str__(self):
        return f"{self.customer.username} applied for {self.job.job_title}"


class JobOpening(models.Model):
    job = models.ForeignKey(
        JobNotification,
        on_delete=models.CASCADE,
        related_name='specialized_openings',
    )
    name = models.CharField(max_length=200)
    description = models.TextField()
    price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    remote_friendly = models.BooleanField(default=False)
    picture = models.URLField(max_length=500, blank=True, default='')

    def __str__(self):
        return f"{self.name} ({self.job.job_title})"