function showToast(message) {
    const toast = document.getElementById('toast');
    if (!toast) return;
    toast.textContent = message;
    toast.classList.add('show');
    clearTimeout(toast._timer);
    toast._timer = setTimeout(() => {
        toast.classList.remove('show');
    }, 3000);
}

document.addEventListener('DOMContentLoaded', () => {
    // Live filter on Explore Clubs page
    const clubSearch = document.getElementById('club-search');
    const categoryFilter = document.getElementById('category-filter');
    const clubCards = document.querySelectorAll('.club-card');
    const clubsEmpty = document.getElementById('clubs-empty');

    if (clubSearch && categoryFilter) {
        const filterClubs = () => {
            const query = clubSearch.value.trim().toLowerCase();
            const category = categoryFilter.value;
            let visible = 0;

            clubCards.forEach((card) => {
                const matchesQuery =
                    card.dataset.name.includes(query) ||
                    card.dataset.desc.includes(query) ||
                    card.dataset.category.includes(query);
                const matchesCategory =
                    category === 'all' || card.dataset.category === category;

                const show = matchesQuery && matchesCategory;
                card.classList.toggle('hidden', !show);
                if (show) visible++;
            });

            if (clubsEmpty) {
                clubsEmpty.classList.toggle('hidden', visible > 0);
            }
        };

        clubSearch.addEventListener('input', filterClubs);
        categoryFilter.addEventListener('change', filterClubs);
    }

    // Live filter on Explore Events page
    const eventSearch = document.getElementById('event-search');
    const clubFilter = document.getElementById('club-filter');
    const eventCards = document.querySelectorAll('.event-card');
    const eventsEmpty = document.getElementById('events-empty');

    if (eventSearch && clubFilter) {
        const filterEvents = () => {
            const query = eventSearch.value.trim().toLowerCase();
            const club = clubFilter.value;
            let visible = 0;

            eventCards.forEach((card) => {
                const matchesQuery =
                    card.dataset.title.includes(query) ||
                    card.dataset.desc.includes(query) ||
                    card.dataset.club.includes(query);
                const matchesClub = club === 'all' || card.dataset.club === club;

                const show = matchesQuery && matchesClub;
                card.classList.toggle('hidden', !show);
                if (show) visible++;
            });

            if (eventsEmpty) {
                eventsEmpty.classList.toggle('hidden', visible > 0);
            }
        };

        eventSearch.addEventListener('input', filterEvents);
        clubFilter.addEventListener('change', filterEvents);
    }

    // Live filter on Announcements page
    const announcementSearch = document.getElementById('announcement-search');
    const announcementClubFilter = document.getElementById('announcement-club-filter');
    const announcementCards = document.querySelectorAll('.announcement-card');
    const announcementsEmpty = document.getElementById('announcements-empty');

    if (announcementSearch && announcementClubFilter) {
        const filterAnnouncements = () => {
            const query = announcementSearch.value.trim().toLowerCase();
            const club = announcementClubFilter.value;
            let visible = 0;

            announcementCards.forEach((card) => {
                const matchesQuery =
                    card.dataset.title.includes(query) ||
                    card.dataset.message.includes(query) ||
                    card.dataset.club.includes(query);
                const matchesClub = club === 'all' || card.dataset.club === club;

                const show = matchesQuery && matchesClub;
                card.classList.toggle('hidden', !show);
                if (show) visible++;
            });

            if (announcementsEmpty) {
                announcementsEmpty.classList.toggle('hidden', visible > 0);
            }
        };

        announcementSearch.addEventListener('input', filterAnnouncements);
        announcementClubFilter.addEventListener('change', filterAnnouncements);
    }

    // Live search for super user tables
    const tableSearch = document.getElementById('table-search');
    if (tableSearch && tableSearch.dataset.target) {
        const rows = document.querySelectorAll(tableSearch.dataset.target);
        tableSearch.addEventListener('input', () => {
            const query = tableSearch.value.trim().toLowerCase();
            rows.forEach((row) => {
                const text = row.dataset.search || '';
                row.classList.toggle('hidden', !text.includes(query));
            });
        });
    }

    // Confirmation prompt for destructive forms
    document.querySelectorAll('form[data-confirm]').forEach((form) => {
        form.addEventListener('submit', (event) => {
            if (!window.confirm(form.dataset.confirm)) {
                event.preventDefault();
            }
        });
    });

    // Live preview for profile photo upload
    const photoInput = document.getElementById('photo-input');
    const photoPreview = document.getElementById('photo-preview');
    const photoFallback = document.getElementById('photo-preview-fallback');
    if (photoInput && photoPreview) {
        photoInput.addEventListener('change', () => {
            const file = photoInput.files && photoInput.files[0];
            if (!file) return;
            if (!file.type.startsWith('image/')) {
                showToast('Please select a valid image file.');
                return;
            }
            const reader = new FileReader();
            reader.onload = (e) => {
                photoPreview.src = e.target.result;
                photoPreview.classList.remove('hidden');
                if (photoFallback) photoFallback.classList.add('hidden');
            };
            reader.readAsDataURL(file);
        });
    }

    // Send club join request via fetch
    const joinForms = document.querySelectorAll('.join-form');
    joinForms.forEach((form) => {
        form.addEventListener('submit', async (event) => {
            event.preventDefault();
            const button = form.querySelector('button[type="submit"]');
            if (button.disabled) return;

            const csrfInput = form.querySelector('input[name="csrfmiddlewaretoken"]');
            const originalText = button.textContent;
            button.disabled = true;
            button.textContent = 'Sending...';

            try {
                const response = await fetch(form.action, {
                    method: 'POST',
                    headers: {
                        'X-CSRFToken': csrfInput ? csrfInput.value : '',
                        'X-Requested-With': 'fetch',
                    },
                });
                const data = await response.json();

                if (response.ok && data.ok) {
                    const status = data.status;
                    button.classList.remove('btn-primary');
                    button.classList.add(`status-${status.toLowerCase()}`);
                    button.textContent =
                        status === 'Pending' ? 'Request Sent (Pending)' : status;
                    showToast(data.message);
                } else {
                    button.disabled = false;
                    button.textContent = originalText;
                    showToast('Could not send request. Please try again.');
                }
            } catch (err) {
                button.disabled = false;
                button.textContent = originalText;
                showToast('Network error. Please try again.');
            }
        });
    });
});
