import pandas as pd
from accounts.models import Student

# ضع هنا مسار ملف Excel على جهازك
excel_file = r"C:\Users\sudi\Documents\WalletProject\students.xlsx"

# قراءة الملف
df = pd.read_excel(excel_file)

for index, row in df.iterrows():
    # إنشاء كل طالب
    student, created = Student.objects.get_or_create(
        name=row['Name'],
        seat_number=row['SeatNumber'],
        email=row['Email']
    )
    if created:
        print(f"تم إضافة الطالب: {student.name}")
    else:
        print(f"الطالب موجود بالفعل: {student.name}")

print("تم استيراد جميع الطلاب ✅")