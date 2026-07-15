from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import (
    StringField,
    PasswordField,
    SelectField,
    TextAreaField,
    FloatField,
    IntegerField,
    DateField,
    SubmitField,
)
from wtforms.validators import (
    DataRequired,
    Email,
    Length,
    EqualTo,
    NumberRange,
    Optional,
    URL,
    ValidationError,
)


# --- Auth Forms ---

class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Sign In")


class StudentRegisterForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField(
        "Confirm Password", validators=[DataRequired(), EqualTo("password")]
    )
    name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=100)])
    roll_number = StringField("Roll Number", validators=[DataRequired(), Length(max=20)])
    department = SelectField(
        "Department",
        choices=[
            ("", "Select Department"),
            ("CSE", "Computer Science"),
            ("ECE", "Electronics & Communication"),
            ("EEE", "Electrical & Electronics"),
            ("ME", "Mechanical Engineering"),
            ("CE", "Civil Engineering"),
            ("IT", "Information Technology"),
            ("Other", "Other"),
        ],
        validators=[DataRequired()],
    )
    cgpa = FloatField("CGPA", validators=[DataRequired(), NumberRange(min=0, max=10)])
    phone = StringField("Phone", validators=[DataRequired(), Length(min=10, max=15)])
    year_of_passing = IntegerField(
        "Year of Passing", validators=[DataRequired(), NumberRange(min=2020, max=2035)]
    )
    submit = SubmitField("Register")


class CompanyRegisterForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField(
        "Confirm Password", validators=[DataRequired(), EqualTo("password")]
    )
    name = StringField("Company Name", validators=[DataRequired(), Length(min=2, max=150)])
    description = TextAreaField("Company Description", validators=[Optional(), Length(max=500)])
    website = StringField("Website", validators=[Optional(), URL()])
    hr_name = StringField("HR Contact Name", validators=[DataRequired(), Length(max=100)])
    hr_email = StringField("HR Email", validators=[DataRequired(), Email()])
    hr_phone = StringField("HR Phone", validators=[DataRequired(), Length(min=10, max=15)])
    submit = SubmitField("Register Company")


# --- Student Forms ---

class StudentProfileForm(FlaskForm):
    name = StringField("Full Name", validators=[DataRequired(), Length(min=2, max=100)])
    roll_number = StringField("Roll Number", validators=[DataRequired(), Length(max=20)])
    department = SelectField(
        "Department",
        choices=[
            ("CSE", "Computer Science"),
            ("ECE", "Electronics & Communication"),
            ("EEE", "Electrical & Electronics"),
            ("ME", "Mechanical Engineering"),
            ("CE", "Civil Engineering"),
            ("IT", "Information Technology"),
            ("Other", "Other"),
        ],
        validators=[DataRequired()],
    )
    cgpa = FloatField("CGPA", validators=[DataRequired(), NumberRange(min=0, max=10)])
    phone = StringField("Phone", validators=[DataRequired(), Length(min=10, max=15)])
    year_of_passing = IntegerField(
        "Year of Passing", validators=[DataRequired(), NumberRange(min=2020, max=2035)]
    )
    resume = FileField(
        "Resume (PDF, DOC, DOCX)",
        validators=[Optional(), FileAllowed(["pdf", "doc", "docx"], "Only PDF, DOC, DOCX allowed")],
    )
    submit = SubmitField("Update Profile")


# --- Company Forms ---

class CompanyProfileForm(FlaskForm):
    name = StringField("Company Name", validators=[DataRequired(), Length(min=2, max=150)])
    description = TextAreaField("Company Description", validators=[Optional(), Length(max=500)])
    website = StringField("Website", validators=[Optional(), URL()])
    hr_name = StringField("HR Contact Name", validators=[DataRequired(), Length(max=100)])
    hr_email = StringField("HR Email", validators=[DataRequired(), Email()])
    hr_phone = StringField("HR Phone", validators=[DataRequired(), Length(min=10, max=15)])
    submit = SubmitField("Update Profile")


class PlacementDriveForm(FlaskForm):
    job_title = StringField("Job Title", validators=[DataRequired(), Length(min=2, max=200)])
    job_description = TextAreaField("Job Description", validators=[DataRequired(), Length(max=2000)])
    package_lpa = FloatField("Package (LPA)", validators=[DataRequired(), NumberRange(min=0)])
    eligibility_criteria = TextAreaField(
        "Eligibility Criteria", validators=[Optional(), Length(max=500)]
    )
    application_deadline = DateField(
        "Application Deadline", format="%Y-%m-%d", validators=[DataRequired()]
    )
    submit = SubmitField("Create Drive")
