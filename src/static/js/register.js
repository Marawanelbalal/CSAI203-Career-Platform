const companyField = document.querySelector('#company-field');
const companyInput = document.querySelector('#company_name');
const registrationForm = companyInput.form;

function updateCompanyField() {
  const isRecruiter = registrationForm.elements.role.value === 'Recruiter';
  companyField.hidden = !isRecruiter;
  companyInput.disabled = !isRecruiter;
  companyInput.required = isRecruiter;
}

for (const roleInput of registrationForm.elements.role) {
  roleInput.addEventListener('change', updateCompanyField);
}
window.addEventListener('pageshow', updateCompanyField);
updateCompanyField();
