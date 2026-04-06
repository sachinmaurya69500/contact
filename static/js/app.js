const API_BASE = '/api/contacts';
let currentContacts = [];
let selectedIds = new Set();
let currentAvatarBase64 = null;

// Load User Profile
async function loadUserProfile() {
    const res = await fetch('/api/me');
    if (res.ok) {
        const user = await res.json();
        document.getElementById('profileName').textContent = user.name;
        document.getElementById('profileModalName').textContent = user.name;
        document.getElementById('profileModalEmail').textContent = user.email;
    }
}

// Load & Display Contacts
async function loadContacts() {
    try {
        const res = await fetch(API_BASE);
        if (res.ok) {
            currentContacts = await res.json();

            // Update Dashboard Stats
            document.getElementById('totalContacts').textContent = currentContacts.length;
            document.getElementById('favContacts').textContent = currentContacts.filter(c => c.is_favorite).length;
            document.getElementById('taggedContacts').textContent = currentContacts.filter(c => c.tags && c.tags.length > 0).length;

            renderTable();
        }
    } catch (e) {
        console.error("Error loading contacts:", e);
    }
}

function renderTable() {
    const tbody = document.getElementById('contactsBody');
    tbody.innerHTML = '';

    currentContacts.forEach(contact => {
        const initials = contact.name ? contact.name.split(' ').map(n => n[0]).join('').toUpperCase() : '?';
        const row = document.createElement('tr');
        row.innerHTML = `
            <td><input type="checkbox" class="form-check-input" onchange="toggleSelection('${contact._id}', this.checked)"></td>
            <td>
                <div class="d-flex align-items-center gap-3">
                    <div class="initial-avatar" style="width:45px;height:45px;font-size:1.1rem;">${initials}</div>
                    <strong>${contact.name}</strong>
                </div>
            </td>
            <td>${contact.phone || '-'}</td>
            <td>${contact.email || '-'}</td>
            <td>${contact.company || '-'}</td>
            <td>${(contact.tags || []).map(t => `<span class="tag">${t}</span>`).join('')}</td>
            <td class="text-center">
                <button class="btn btn-sm btn-outline-primary me-1" onclick="editContact('${contact._id}')">Edit</button>
                <button class="btn btn-sm btn-outline-danger" onclick="deleteContact('${contact._id}')">Delete</button>
            </td>
        `;
        tbody.appendChild(row);
    });
}

// Toggle Selection for Bulk Delete
function toggleSelection(id, checked) {
    if (checked) selectedIds.add(id);
    else selectedIds.delete(id);
    const bulkBar = document.getElementById('bulkBar');
    bulkBar.classList.toggle('d-none', selectedIds.size === 0);
    document.getElementById('selectedCount').textContent = `${selectedIds.size} selected`;
}

// Save Contact (Now properly saves and refreshes dashboard)
async function saveContact() {
    const id = document.getElementById('contactId').value;
    const payload = {
        name: document.getElementById('name').value.trim(),
        phone: document.getElementById('phone').value.trim(),
        email: document.getElementById('email').value.trim(),
        company: document.getElementById('company').value.trim(),
        jobTitle: document.getElementById('jobTitle').value.trim(),
        address: document.getElementById('address').value.trim(),
        tags: document.getElementById('tagsInput').value.split(',').map(t => t.trim()).filter(t => t),
        avatar: currentAvatarBase64
    };

    if (!payload.name || !payload.phone) {
        alert("Name and Phone are required!");
        return;
    }

    const method = id ? 'PUT' : 'POST';
    const url = id ? `${API_BASE}/${id}` : API_BASE;

    const res = await fetch(url, {
        method: method,
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
    });

    if (res.ok) {
        bootstrap.Modal.getInstance(document.getElementById('contactModal')).hide();
        currentAvatarBase64 = null;
        await loadContacts();           // Refresh dashboard immediately
        alert(id ? "Contact updated successfully!" : "✅ Contact saved successfully!");
    } else {
        alert("Failed to save contact");
    }
}

function showAddModal() {
    document.getElementById('contactForm').reset();
    document.getElementById('contactId').value = '';
    document.getElementById('modalTitle').textContent = 'Add New Contact';
    document.getElementById('avatarImage').style.display = 'none';
    document.getElementById('avatarInitial').style.display = 'flex';
    new bootstrap.Modal(document.getElementById('contactModal')).show();
}

async function editContact(id) {
    const res = await fetch(`${API_BASE}/${id}`);
    if (res.ok) {
        const contact = await res.json();
        document.getElementById('contactId').value = contact._id;
        document.getElementById('name').value = contact.name || '';
        document.getElementById('phone').value = contact.phone || '';
        document.getElementById('email').value = contact.email || '';
        document.getElementById('company').value = contact.company || '';
        document.getElementById('jobTitle').value = contact.jobTitle || '';
        document.getElementById('address').value = contact.address || '';
        document.getElementById('tagsInput').value = (contact.tags || []).join(', ');

        if (contact.avatar) {
            document.getElementById('avatarImage').src = contact.avatar;
            document.getElementById('avatarImage').style.display = 'block';
            document.getElementById('avatarInitial').style.display = 'none';
        }

        document.getElementById('modalTitle').textContent = 'Edit Contact';
        new bootstrap.Modal(document.getElementById('contactModal')).show();
    }
}

async function deleteContact(id) {
    if (confirm("Delete this contact permanently?")) {
        await fetch(`${API_BASE}/${id}`, { method: 'DELETE' });
        await loadContacts();
    }
}

async function bulkDelete() {
    if (confirm(`Delete ${selectedIds.size} contacts?`)) {
        for (let id of selectedIds) {
            await fetch(`${API_BASE}/${id}`, { method: 'DELETE' });
        }
        selectedIds.clear();
        document.getElementById('bulkBar').classList.add('d-none');
        await loadContacts();
    }
}

function clearSelection() {
    selectedIds.clear();
    document.getElementById('bulkBar').classList.add('d-none');
}

function toggleSelectAll() {
    const checked = document.getElementById('selectAll').checked;
    document.querySelectorAll('#contactsBody input[type="checkbox"]').forEach(cb => cb.checked = checked);
}

function previewAvatar(e) {
    const file = e.target.files[0];
    if (file) {
        const reader = new FileReader();
        reader.onload = function(ev) {
            currentAvatarBase64 = ev.target.result;
            document.getElementById('avatarImage').src = currentAvatarBase64;
            document.getElementById('avatarImage').style.display = 'block';
            document.getElementById('avatarInitial').style.display = 'none';
        };
        reader.readAsDataURL(file);
    }
}

async function logout() {
    await fetch('/api/logout', { method: 'POST' });
    window.location.href = '/login';
}

function showProfileModal() {
    new bootstrap.Modal(document.getElementById('profileModal')).show();
}

// Initialize
window.onload = async () => {
    await loadUserProfile();
    await loadContacts();
};