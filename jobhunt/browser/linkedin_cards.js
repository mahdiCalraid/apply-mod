// Run with javascript_tool on a LinkedIn job-search results page that Claude
// opened in its own tab of the user's signed-in browser (the URLs come from the
// run receipt's browser_plan; skills/job-hunt/DISCOVER.md B1). It only reads
// the cards already on screen: no clicks, no paging, no requests. Human pace:
// one results page at a time, a few seconds apart, a small number per cycle.
// The tool truncates long output (~1,000 chars), so this prints compact
// tab-separated rows, START..START+N. Run it with START = 0, then 10, then 20
// until it prints "end". Append the rows to a .tsv file and load them with
//   python3 jobhunt/bank.py add-tsv FILE.tsv --source linkedin_browser --query "<phrase> @ <place>"
// Columns: linkedin_id, title, company, location, applied(0/1).
// Written for the "search-results" layout (job id in componentkey). LinkedIn
// changes its markup often: if it returns 0 cards, read the page with
// get_page_text instead and build the records by hand.
(() => {
  const START = 0, N = 10;
  const seen = new Set(), rows = [];
  document.querySelectorAll('main [componentkey]').forEach(e => {
    const m = (e.getAttribute('componentkey') || '').match(/(4\d{9})/);
    if (!m || seen.has(m[1])) return;
    let lines = e.innerText.split('\n').map(s => s.trim()).filter(s => s &&
      !/^(Promoted|Viewed|Saved|Applied|Easy Apply|·|•)$/.test(s) &&
      !/alumni|connection|benefit|Posted|ago$|Verified|early applicant|reviewing applicants|\$\d/.test(s));
    lines = lines.filter((s, i) => i === 0 || s !== lines[i - 1]);  // titles are often printed twice
    if (lines.length < 3) return;
    seen.add(m[1]);
    const cut = s => s.replace(/\t/g, ' ').slice(0, 70);
    rows.push([m[1], cut(lines[0]), cut(lines[1]), cut(lines[2]), /\bApplied\b/.test(e.innerText) ? 1 : 0].join('\t'));
  });
  const part = rows.slice(START, START + N);
  return rows.length + ' cards\n' + part.join('\n') + (START + N >= rows.length ? '\nend' : '');
})()
