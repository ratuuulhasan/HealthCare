const menu = document.querySelector('.menu-toggle');
menu.addEventListener('click', () => {
  menu.setAttribute('aria-expanded', document.querySelector('#main-menu').classList.toggle('open'));
});
const params = new URLSearchParams(location.search);
document.querySelectorAll('form[method=get] select').forEach(el => {
  if (params.has(el.name)) el.value = params.get(el.name);
});
const toggle = document.querySelector('#view-mode');
if (toggle) toggle.addEventListener('click', () => {
  const list = document.querySelector('#cards').classList.toggle('list');
  toggle.textContent = list ? 'কার্ড দেখুন' : 'তালিকা দেখুন';
  toggle.setAttribute('aria-pressed', list);
});
for (const [parent, child] of [['division', 'district'], ['district', 'upazila']]) {
  const source = document.querySelector('select[name=' + parent + ']');
  const target = document.querySelector('select[name=' + child + ']') || (child === 'upazila' && document.querySelector('select[name=location]'));
  if (!source || !target) continue;
  source.addEventListener('change', async () => {
    const value = source.value;
    target.replaceChildren(new Option('Select ' + child, ''));
    target.dispatchEvent(new Event('change'));
    if (!value) return;
    try {
      const response = await fetch('/locations/options/?' + parent + '=' + encodeURIComponent(value));
      if (!response.ok) throw new Error('Location request failed');
      const items = await response.json();
      if (source.value !== value) return;
      for (const item of items) target.add(new Option(item.name_bn || item.name, item.id));
    } catch {
      if (source.value !== value) return;
      target.replaceChildren(new Option('লোড হয়নি — আগের নির্বাচন আবার বেছে নিন', ''));
    }
  });
}
// Enhance the server-validated date/time control with the chamber's free slots.
for (const field of document.querySelectorAll('input[name="start"][type="datetime-local"]')) {
  const chamber = field.form.querySelector('select[name="chamber"]');
  if (!chamber) continue;
  const day = document.createElement('input');
  day.type = 'date';
  day.value = field.value.split('T')[0];
  day.setAttribute('aria-label', 'Appointment date in Bangladesh');
  const times = document.createElement('select');
  times.setAttribute('aria-label', 'Available appointment time');
  const feedback = document.createElement('p');
  feedback.setAttribute('role', 'status');
  field.after(day, times, feedback);
  field.type = 'hidden';
  day.required = times.required = true;
  let sequence = 0;
  async function refreshTimes() {
    const current = ++sequence;
    const saved = field.value;
    field.value = '';
    times.replaceChildren(new Option('Select time', ''));
    feedback.textContent = 'Choose a chamber and date to see available times.';
    if (!chamber.value || !day.value) return;
    try {
      const response = await fetch('/chambers/' + chamber.value + '/slots/?date=' + day.value);
      if (!response.ok) throw new Error();
      const data = await response.json();
      if (sequence !== current) return;
      for (const slot of data.slots) times.add(new Option(slot, slot));
      if (saved && saved.startsWith(day.value + 'T') && data.slots.includes(saved.slice(11,16))) {
        times.value = saved.slice(11,16);
        field.value = saved;
      }
      feedback.textContent = data.slots.length ? 'Times shown in Bangladesh local time.' : 'No available times on this date.';
    } catch {
      if (sequence !== current) return;
      field.type = 'datetime-local';
      day.remove(); times.remove();
      feedback.textContent = 'Enter a date and time. Availability will be checked when you submit.';
    }
  }
  chamber.addEventListener('change', refreshTimes);
  day.addEventListener('change', refreshTimes);
  times.addEventListener('change', () => {field.value = times.value ? day.value + 'T' + times.value : '';});
  refreshTimes();
}
const accountToggle = document.querySelector('input[name=create_account]');
if (accountToggle) {
  const details = document.querySelector('#account-fields');
  function showAccountFields() {
    details.hidden = details.disabled = !accountToggle.checked;
  }
  accountToggle.addEventListener('change', showAccountFields);
  showAccountFields();
}
const columns = document.querySelector('#column-count');
if (columns) columns.addEventListener('change', () => {
  document.querySelector('#cards').style.setProperty('--columns', columns.value);
});

// Mark the current section and support keyboard dismissal of mobile navigation.
document.querySelectorAll('#main-menu a').forEach(link => {
  if (location.pathname === link.pathname ||
      (link.pathname !== '/' && location.pathname.startsWith(link.pathname))) {
    link.setAttribute('aria-current', 'page');
  }
});
document.addEventListener('keydown', event => {
  if (event.key === 'Escape' && document.querySelector('#main-menu').classList.contains('open')) {
    document.querySelector('#main-menu').classList.remove('open');
    menu.setAttribute('aria-expanded', 'false');
    menu.focus();
  }
});

// Search destinations have independent fields so doctor filters never reach hospital search.
const searchLinks = document.querySelectorAll('[data-search-panel]');
function selectSearch(panelId) {
  searchLinks.forEach(link => {
    const active = link.dataset.searchPanel === panelId;
    link.classList.toggle('active', active);
    if (active) link.setAttribute('aria-current', 'true');
    else link.removeAttribute('aria-current');
    document.getElementById(link.dataset.searchPanel).hidden = !active;
  });
}
if (searchLinks.length) {
  selectSearch(location.hash === '#hospital-search' ? 'hospital-search' : 'doctor-search');
  searchLinks.forEach(link => link.addEventListener('click', event => {
    event.preventDefault();
    selectSearch(link.dataset.searchPanel);
    document.getElementById(link.dataset.searchPanel).querySelector('input, select').focus();
  }));
}

// Keep password visibility optional and keyboard accessible.
document.querySelectorAll('input[type="password"]').forEach(field => {
  const control = document.createElement('button');
  control.type = 'button';
  control.className = 'password-toggle';
  control.textContent = 'পাসওয়ার্ড দেখুন';
  control.setAttribute('aria-pressed', 'false');
  if (field.id) control.setAttribute('aria-controls', field.id);
  control.addEventListener('click', () => {
    const visible = field.type === 'password';
    field.type = visible ? 'text' : 'password';
    control.textContent = visible ? 'পাসওয়ার্ড লুকান' : 'পাসওয়ার্ড দেখুন';
    control.setAttribute('aria-pressed', String(visible));
  });
  field.after(control);
});
document.querySelector('.form-error-summary')?.focus();

// Profile tools use native capabilities; failed clipboard access keeps the URL selectable.
const profileLink = document.getElementById('profile-share-url');
const shareStatus = document.querySelector('.profile-share-status');
async function copyProfileLink() {
  if (!profileLink) return;
  try {
    await navigator.clipboard.writeText(profileLink.value);
    shareStatus.textContent = 'লিংক কপি হয়েছে।';
  } catch {
    profileLink.focus(); profileLink.select();
    shareStatus.textContent = 'লিংক নির্বাচন করা হয়েছে। কপি করুন।';
  }
}
document.querySelector('[data-profile-copy]')?.addEventListener('click', copyProfileLink);
document.querySelector('[data-profile-share]')?.addEventListener('click', async () => {
  if (navigator.share && profileLink) {
    try { await navigator.share({title: document.title, url: profileLink.value}); }
    catch (error) { if (error.name !== 'AbortError') await copyProfileLink(); }
  } else await copyProfileLink();
});
document.querySelector('[data-profile-print]')?.addEventListener('click', () => window.print());

const profileTabs = [...document.querySelectorAll('.profile-section-tabs a')];
if (profileTabs.length) {
  document.querySelector('.profile-section-tabs').setAttribute('role', 'tablist');
  function selectProfileTab(hash) {
    const selected = profileTabs.find(tab => tab.hash === hash);
    if (!selected) return;
    profileTabs.forEach((tab, index) => {
      const active = tab === selected;
      tab.id = `profile-tab-${index}`;
      tab.setAttribute('role', 'tab');
      tab.setAttribute('aria-selected', String(active));
      tab.setAttribute('aria-controls', tab.hash.slice(1));
      tab.tabIndex = active ? 0 : -1;
      const panel = document.getElementById(tab.hash.slice(1));
      panel.hidden = !active;
      panel.setAttribute('role', 'tabpanel');
      panel.setAttribute('aria-labelledby', tab.id);
    });
  }
  profileTabs.forEach((tab, index) => {
    tab.addEventListener('click', event => {
      event.preventDefault();
      selectProfileTab(tab.hash);
      history.replaceState(null, '', tab.hash);
    });
    tab.addEventListener('keydown', event => {
      if (!['ArrowLeft', 'ArrowRight', 'Home', 'End'].includes(event.key)) return;
      event.preventDefault();
      const next = event.key === 'Home' ? 0 : event.key === 'End' ? profileTabs.length - 1
        : (index + (event.key === 'ArrowRight' ? 1 : -1) + profileTabs.length) % profileTabs.length;
      profileTabs[next].focus(); profileTabs[next].click();
    });
  });
  selectProfileTab(profileTabs.some(tab => tab.hash === location.hash) ? location.hash : '#doctor-chambers');
  addEventListener('hashchange', () => selectProfileTab(location.hash));
}
