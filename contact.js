// Prism Thief — runtime-assembled contact links (issue #25).
// The email address is never present as a contiguous string in the served
// HTML, where harvester bots scrape it. Links carry the parts in data
// attributes; this script joins them into a mailto: href on load. Without
// JS the link still points at the page's contact section, where the
// Instagram DM route lives.
(function () {
  function assemble(el) {
    var user = el.getAttribute('data-email-user');
    var domain = el.getAttribute('data-email-domain');
    if (!user || !domain) return;
    var href = 'mailto:' + user + '@' + domain;
    var params = [];
    var subject = el.getAttribute('data-email-subject');
    var body = el.getAttribute('data-email-body');
    if (subject) params.push('subject=' + encodeURIComponent(subject));
    if (body) params.push('body=' + encodeURIComponent(body));
    if (params.length) href += '?' + params.join('&');
    el.setAttribute('href', href);
    if (el.getAttribute('data-email-text') === 'address') {
      el.textContent = user + '@' + domain;
    }
  }

  function init() {
    var links = document.querySelectorAll('a.email-link');
    for (var i = 0; i < links.length; i++) assemble(links[i]);
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
