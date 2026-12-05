const skillsInput = document.querySelector('#skills');
const addButton = document.querySelector('#add-skill');
const skillList = document.querySelector('#skill-list');
const status = document.querySelector('#skill-status');
const storedSkills = document.createElement('input');
const skills = new Map();

storedSkills.type = 'hidden';
storedSkills.name = skillsInput.name;
skillsInput.removeAttribute('name');
skillsInput.after(storedSkills);
addButton.hidden = false;
document.querySelector('#skills-help').textContent = 'Type a skill and press Enter to add it. Save changes to keep your list.';

function syncSkills() {
  storedSkills.value = [...skills.values()].join(', ');
}

function addSkills() {
  const entries = skillsInput.value.split(',').map((skill) => skill.trim()).filter(Boolean);
  skillsInput.value = '';

  for (const skill of entries) {
    const key = skill.toLowerCase();
    if (skills.has(key)) {
      status.textContent = `${skill} is already in your list.`;
      continue;
    }

    const item = document.createElement('li');
    const label = document.createElement('span');
    const removeButton = document.createElement('button');
    label.textContent = skill;
    removeButton.type = 'button';
    removeButton.textContent = '×';
    removeButton.setAttribute('aria-label', `Remove ${skill}`);
    removeButton.addEventListener('click', () => {
      skills.delete(key);
      item.remove();
      syncSkills();
      status.textContent = `Removed ${skill}.`;
      skillsInput.focus();
    });
    item.append(label, removeButton);
    skillList.append(item);
    skills.set(key, skill);
    status.textContent = `Added ${skill}.`;
  }

  syncSkills();
}

skillsInput.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && !event.isComposing) {
    event.preventDefault();
    addSkills();
  }
});
addButton.addEventListener('click', () => {
  addSkills();
  skillsInput.focus();
});
skillsInput.form.addEventListener('submit', addSkills);
addSkills();
status.textContent = '';
