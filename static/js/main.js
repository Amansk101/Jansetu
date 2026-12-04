document.addEventListener('DOMContentLoaded',()=>{document.querySelectorAll('[data-confirm]').forEach(el=>el.addEventListener('click',e=>{if(!window.confirm(el.dataset.confirm))e.preventDefault()}));document.querySelectorAll('form').forEach(form=>form.addEventListener('submit',()=>{const button=form.querySelector('button[type="submit"],button:not([type])');if(button&&!button.dataset.busy){button.dataset.busy='1';button.dataset.label=button.innerHTML;button.disabled=true;button.textContent='Please wait…';}}));const action=document.getElementById('officerAction'),remark=document.getElementById('officerRemark');if(action&&remark){const sync=()=>{const decision=['approve','reject'].includes(action.value);remark.required=decision;remark.placeholder=decision?'A reason is required for this final decision':'Add a note for the case record';};action.addEventListener('change',sync);sync();}});
/* Visual refresh: glass public navigation + gentle reveal-on-scroll for cards. */
(function () {
  var nav = document.querySelector('.public-nav');
  if (nav) {
    var onScroll = function () { nav.classList.toggle('is-scrolled', window.scrollY > 8); };
    onScroll();
    window.addEventListener('scroll', onScroll, { passive: true });
  }
  var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce || !('IntersectionObserver' in window)) return;
  var nodes = [].slice.call(document.querySelectorAll('.feature-card,.metric,.module-card,.panel')).filter(function (el) {
    return !el.closest('.hero') && el.getBoundingClientRect().top > window.innerHeight * 0.92;
  });
  if (!nodes.length) return;
  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (entry) {
      if (!entry.isIntersecting) return;
      var el = entry.target;
      el.classList.add('is-visible');
      setTimeout(function () { el.classList.remove('js-reveal', 'is-visible'); }, 700);
      io.unobserve(el);
    });
  }, { rootMargin: '0px 0px -8% 0px', threshold: 0.05 });
  nodes.forEach(function (el) { el.classList.add('js-reveal'); io.observe(el); });
})();
/* Workspace sidebar: desktop collapse + mobile off-canvas drawer. */
(function () {
  var toggle = document.getElementById('sidebarToggle');
  var isDesktop = function () { return window.matchMedia('(min-width:992px)').matches; };
  function openMobile() { document.body.classList.add('sidebar-open'); document.body.style.overflow = 'hidden'; }
  function closeMobile() { document.body.classList.remove('sidebar-open'); document.body.style.overflow = ''; }
  if (toggle) {
    toggle.addEventListener('click', function () {
      if (isDesktop()) { document.body.classList.toggle('sidebar-collapsed'); }
      else { document.body.classList.contains('sidebar-open') ? closeMobile() : openMobile(); }
    });
  }
  Array.prototype.forEach.call(document.querySelectorAll('[data-sidebar-close]'), function (el) {
    el.addEventListener('click', closeMobile);
  });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape') closeMobile(); });
  window.addEventListener('resize', function () { if (isDesktop()) closeMobile(); });
})();
/* Drag-and-drop file upload: upgrades any container holding a file input. */
(function () {
  function enableDropzone(zone) {
    if (!zone || zone.dataset.dropzoneReady) return;
    var input = zone.querySelector('input[type="file"]');
    if (!input) return;
    zone.dataset.dropzoneReady = '1';
    ['dragenter', 'dragover'].forEach(function (ev) {
      zone.addEventListener(ev, function (e) { e.preventDefault(); zone.classList.add('drag-over'); });
    });
    ['dragleave', 'dragend'].forEach(function (ev) {
      zone.addEventListener(ev, function (e) {
        if (e.target === zone) zone.classList.remove('drag-over');
      });
    });
    zone.addEventListener('drop', function (e) {
      e.preventDefault();
      zone.classList.remove('drag-over');
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files.length) {
        try { input.files = e.dataTransfer.files; } catch (err) { /* older browsers */ }
        input.dispatchEvent(new Event('change', { bubbles: true }));
      }
    });
  }
  window.enableDropzone = enableDropzone;
  document.addEventListener('DOMContentLoaded', function () {
    Array.prototype.forEach.call(document.querySelectorAll('.dropzone'), enableDropzone);
  });
})();
