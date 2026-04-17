from django import forms

# نموذج تسجيل الدخول: اسم المستخدم/كلمة المرور = الرقم الجامعي (student_id)
from .models import Post, Student, Ticket, Transaction


class LoginForm(forms.Form):
    student_id = forms.CharField(label="الرقم الجامعي", max_length=20, widget=forms.TextInput(attrs={"placeholder": "Student ID"}))
    password = forms.CharField(label="كلمة المرور", widget=forms.PasswordInput(attrs={"placeholder": "Student ID"}))


# نموذج رفع الإيصال: يتم إنشاء Transaction بحالة Pending افتراضياً في الـView
class ReceiptUploadForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ["amount", "receipt"]
        widgets = {
            "amount": forms.NumberInput(attrs={"step": "0.01", "placeholder": "Amount"}),
        }


# نموذج إنشاء منشور داخل الـFeed
class PostForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = ["body"]
        widgets = {
            "body": forms.Textarea(attrs={"rows": 4, "placeholder": "اكتب منشورك..."}),
        }


# نموذج تعديل ملف الطالب (Profile)
class ProfileForm(forms.ModelForm):
    class Meta:
        model = Student
        fields = ["name", "bio", "avatar", "cover"]
        widgets = {
            "bio": forms.Textarea(attrs={"rows": 3, "placeholder": "نبذة تعريفية قصيرة..."}),
        }


# نموذج طلب مباشر للإدارة
class TicketForm(forms.ModelForm):
    class Meta:
        model = Ticket
        fields = ["subject", "body"]
        widgets = {
            "subject": forms.TextInput(attrs={"placeholder": "عنوان الطلب"}),
            "body": forms.Textarea(attrs={"rows": 5, "placeholder": "اكتب تفاصيل الطلب..."}),
        }
