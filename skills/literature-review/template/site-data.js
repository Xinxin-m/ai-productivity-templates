// Site menu and search index. Add one page entry per page and one paper entry per paper card.
// A page's summary is the sentence on its overview card. Loaded with a <script> tag so it works from file://.
window.SITE = {
  nav: [
    {group: 'Start', pages: [
      {title: 'Overview', href: 'index.html'},
    ]},
    {group: 'Literature', pages: [
      {title: 'Topic Name', href: 'topic.html', summary: 'The question this group of papers answers, in one sentence.'},
    ]},
    {group: 'Methods', pages: [
      {title: 'Method Name', href: 'method.html', summary: 'What the method estimates and when a paper needs it.'},
    ]},
  ],
  papers: [
    {title: 'Title Of The Paper In Title Case', authors: 'Author & Author', year: 2020, href: 'topic.html#author-2020'},
    {title: 'A Theory Paper With One Key Equation', authors: 'Author', year: 2015, href: 'topic.html#author-2015'},
  ],
};
