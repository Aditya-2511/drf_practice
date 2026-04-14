from django.db import models
from django.contrib.auth.models import User
from django.core.validators import MinValueValidator, MaxValueValidator
from django.db.models import Avg

# Model 1: CATEGORY (Parent table)

class Category(models.Model):
    name = models.CharField(
        max_length=100,
        unique=True,
        help_text="e.g., 'Programming', 'Data Science'"
    )

    description = models.TextField(
        blank=True,
        null=True,
        help_text="Detailed description of this category"
    )

    slug = models.SlugField(
        unique=True,
        blank=True,
        help_text="URL-friendly name (auto-generated if blank)"
    ) 
    created_at = models.DateTimeField(auto_now_add=True)

    def save(self, *args, **kwargs):
        """Override save method to auto-generate slug if not provided"""
        if not self.slug:
            from django.utils.text import slugify
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        """Define how object appears in admin and shell"""
        return self.name
    
    class Meta:
        """Meta class provides metadata about the model"""
        verbose_name_plural = "Categories"
        ordering = ['name']

# Model 2: INSTRUCTOR (Related to User)

class Instructor(models.Model):
    user = models.OneToOneField(
        User,
        on_delete=models.CASCADE,
        related_name='instructor_profile'
    )

    bio = models.TextField(help_text="Professional background")
    website = models.URLField(blank=True)
    years_of_experience = models.IntegerField(
        default=0,
        validators=[MinValueValidator(0), MaxValueValidator(50)]
    )
    hourly_rate = models.DecimalField(
        max_digits=8,
        decimal_places = 2,
        default=0.00
    )
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"Prof. {self.user.get_full_name() or self.user.username}"
    
    @property
    def full_name(self):
        """Virtual field - not stored in database"""
        return self.user.get_full_name()
    
# Model 3: COURSE (Main entity)

class Course(models.Model):
    title = models.CharField(
        max_length=200,
        help_text="Full course title"
    )
    subtitle = models.CharField(
        max_length=300,
        blank=True,
        help_text="Short tagline or subtitle"
    )
    description = models.TextField(
        help_text="Complete course description"
    )
    price = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        default=0.00,
        help_text="Course price in USD"
    )
    duration_hours = models.IntegerField(
        default=0,
        help_text="Total course duration in hours"
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='courses', 
        help_text="Select a category for this course"
    )
    instructor = models.ForeignKey(
        Instructor,
        on_delete=models.CASCADE,
        related_name='courses',
        help_text="Who teaches this course"
    )
    students = models.ManyToManyField(
        'Student',
        blank=True,
        related_name='enrolled_courses',
        help_text="Students enrolled in this course"
    )
    is_published = models.BooleanField(
        default=False,
        help_text = "Show on website?"
    )
    is_featured=models.BooleanField(
        default=False,
        help_text="Show on homepage?"
    )
    course_image = models.ImageField(
        upload_to='course_images/',
        blank=True,
        null=True,
        help_text="Course cover image"
    )

    LEVEL_CHOICES = [
        ('BEGINEER', 'Beginner'),
        ('INTERMEDIATE', 'Intermediate'),
        ('ADVANCED', 'Advanced'),
        ('ALL', 'All Levels'),
    ]

    level = models.CharField(
        max_length=20,
        choices=LEVEL_CHOICES,
        default='BEGINNER',
        help_text="Course difficulty level"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    published_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return self.title
    
    def is_free(self):
        return self.price == 0
    
    @property
    def student_count(self):
        return self.students.count()
    
    def get_lesson_count(self):
        return self.lessons.count()
    
    def get_completion_rate(self):
        from .models import Enrollment
        enrollments = Enrollment.objects.filter(course=self)
        if enrollments.exists():
            avg_progress = enrollments.aggregate(Avg('progress_percentage'))
            return avg_progress['progress_percentage__avg']
        return 0
    
    def is_enrolled(self, student):
        return self.students.filter(id=student.id).exists()
    
    @property
    def formatted_price(self):
        return f"${self.price:.2f}"
    
    @property
    def short_description(self):
        return self.description[:100] + "..." if len(self.description) > 100 else self.description
    
    class Meta:
        verbose_name = "Course"
        verbose_name_plural = "Courses"
        ordering = ['-created_at']
        unique_together = ['title', 'instructor']
        indexes = [
            models.Index(fields=['title']),
            models.Index(fields=['-created_at']),
            models.Index(fields=['price']),
        ]
        permissions = [
            ("can_publish_course", "Can publish/unpublish courses"),
            ("can_approve_reviews", "Can approve course reviews"),
        ]

# Model 4

class Student(models.Model):
    user = models.OneToOneField(
        User,
        on_delete = models.CASCADE,
        related_name='student_profile'
    )

    date_of_birth=models.DateField(blank=True, null=True)
    email_verified=models.BooleanField(default=False)
    average_rating=models.DecimalField(
        max_digits=3,
        decimal_places=2,
        default=0.00
    )

    last_login = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.user.get_full_name() or self.user.username
    

# Model 5

class Lesson(models.Model):
    course = models.ForeignKey(
        Course,
        on_delete=models.CASCADE,
        related_name='lessons',
        help_text="Which course this lesson belongs to"
    )
    title = models.CharField(max_length=200)
    content=models.TextField(help_text="Lesson content/text")
    video_url = models.URLField(blank=True, help_text="Youtube/Vimeo URL")
    video_duration_minutes = models.IntegerField(default=0)

    order = models.IntegerField(
        default=0,
        help_text="Lesson number in course"
    )
    is_preview = models.BooleanField(
        default=False,
        help_text="Can non-enrolled student preview?"
    )
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return f"{self.course.title} - Lesson {self.order}: {self.title}"
    
    class Meta:
        ordering = ['order']
        unique_together = ['course', 'order']

# Model 6
class Enrollment(models.Model):
    course = models.ForeignKey(
        Course, 
        on_delete = models.CASCADE,
        related_name = 'enrollments'
    )
    student = models.ForeignKey(
        Student,
        on_delete=models.CASCADE,
        related_name='enrollments'
    )

    enrolled_date = models.DateTimeField(auto_now_add=True)
    completion_date = models.DateTimeField(blank=True, null=True)
    progress_percentage = models.IntegerField(default=0)

    STATUS_CHOICES = [
        ('ENROLLED', 'Enrolled'),
        ('IN_PROGRESS', 'In Progress'),
        ('COMPLETED', 'Completed'),
        ('DROPPED', 'Dropped'),
    ]

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='ENROLLED'
    )
    
    def __str__(self):
        return f"{self.student} enrolled in {self.course}"
    
    class Meta:
        unique_together = ['course', 'student']
