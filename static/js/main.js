// Smart Club Management System — main.js

document.addEventListener('DOMContentLoaded', function() {

  // ── Topbar date ────────────────────────────────────────────────────────
  const dateEl = document.getElementById('topDate');
  if (dateEl) {
    const now = new Date();
    dateEl.textContent = now.toLocaleDateString('en-IN', {
      weekday: 'short', year: 'numeric', month: 'short', day: 'numeric'
    });
  }

  // ── Sidebar toggle (mobile) ────────────────────────────────────────────
  const toggle  = document.getElementById('sidebarToggle');
  const sidebar = document.getElementById('sidebar');

  if (toggle && sidebar) {
    toggle.addEventListener('click', () => {
      sidebar.classList.toggle('open');
    });

    // Close on outside click
    document.addEventListener('click', (e) => {
      if (!sidebar.contains(e.target) && !toggle.contains(e.target)) {
        sidebar.classList.remove('open');
      }
    });
  }

  // ── Auto-dismiss flash alerts ──────────────────────────────────────────
  document.querySelectorAll('.flash-msg').forEach(alert => {
    setTimeout(() => {
      const bsAlert = bootstrap.Alert.getOrCreateInstance(alert);
      bsAlert.close();
    }, 4500);
  });

  // ── Stat card counter animation ────────────────────────────────────────
  document.querySelectorAll('.stat-value').forEach(el => {
    const raw = el.textContent.trim();
    const num = parseInt(raw.replace(/[^0-9]/g, ''), 10);
    if (!isNaN(num) && num > 0) {
      animateCount(el, 0, num, 800, raw);
    }
  });

  function animateCount(el, start, end, duration, original) {
    const prefix = original.match(/^[^0-9₹]*/) ? original.match(/^([₹]?)/)[0] : '';
    const startTime = performance.now();
    function step(currentTime) {
      const elapsed = currentTime - startTime;
      const progress = Math.min(elapsed / duration, 1);
      const eased = 1 - Math.pow(1 - progress, 3); // ease-out cubic
      const current = Math.floor(start + eased * (end - start));
      el.textContent = prefix + current.toLocaleString('en-IN');
      if (progress < 1) requestAnimationFrame(step);
      else el.textContent = original;
    }
    requestAnimationFrame(step);
  }

  // ── Table row hover highlight ──────────────────────────────────────────
  document.querySelectorAll('.data-table tbody tr').forEach(row => {
    row.addEventListener('mouseenter', () => row.style.background = 'rgba(14,165,233,.03)');
    row.addEventListener('mouseleave', () => row.style.background = '');
  });

  // ── Confirm delete (extra safety) ─────────────────────────────────────
  document.querySelectorAll('[data-confirm]').forEach(el => {
    el.addEventListener('click', function(e) {
      if (!confirm(this.dataset.confirm)) e.preventDefault();
    });
  });

  // ── Date status badges (dashboard) ────────────────────────────────────
  const today = new Date().toISOString().split('T')[0];
  document.querySelectorAll('[data-event-date]').forEach(el => {
    const d = el.dataset.eventDate;
    if (d >= today) {
      el.innerHTML = '<span class="badge-status badge-upcoming">Upcoming</span>';
    } else {
      el.innerHTML = '<span class="badge-status badge-past">Completed</span>';
    }
  });

});
