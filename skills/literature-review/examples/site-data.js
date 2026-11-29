// Site menu and search index for the example site (same format as template/site-data.js).
window.SITE = {
  nav: [
    {group: 'Start', pages: [
      {title: 'Overview', href: 'index.html'},
    ]},
    {group: 'Literature', pages: [
      {title: "Speed And Market Making", href: "speed-and-market-making.html", summary: "How fast traders earn the spread, manage positions and change the cost of liquidity."},
      {title: "Dealer Inventory And Prices", href: "dealer-inventory-and-prices.html", summary: "How dealers’ inventory and capital move prices and liquidity."},
    ]},
    {group: 'Methods', pages: [
      {title: 'Kalman Filter', href: 'kalman-filter.html', summary: 'Split an observed price into a lasting and a temporary part.'},
    ]},
  ],
  papers: [
    {title: "High Frequency Trading And The New Market Makers", authors: "Menkveld", year: 2013, href: "speed-and-market-making.html#menkveld-2013"},
    {title: "Algorithmic Trading And The Market For Liquidity", authors: "Hendershott & Riordan", year: 2013, href: "speed-and-market-making.html#hendershott-riordan-2013"},
    {title: "High Frequency Trading And Extreme Price Movements", authors: "Brogaard et al.", year: 2018, href: "speed-and-market-making.html#brogaard-2018"},
    {title: "Quantifying The High-Frequency Trading \"Arms Race\"", authors: "Aquilina, Budish & O'Neill", year: 2022, href: "speed-and-market-making.html#aquilina-budish-oneill-2022"},
    {title: "Low-Latency Trading", authors: "Hasbrouck & Saar", year: 2013, href: "speed-and-market-making.html#hasbrouck-saar-2013"},
    {title: "Do Inventories Matter In Dealership Markets? Evidence From The London Stock Exchange", authors: "Hansch, Naik & Viswanathan", year: 1998, href: "dealer-inventory-and-prices.html#hansch-naik-viswanathan-1998"},
    {title: "Price Pressures", authors: "Hendershott & Menkveld", year: 2014, href: "dealer-inventory-and-prices.html#hendershott-menkveld-2014"},
    {title: "Stock Market Declines And Liquidity", authors: "Hameed, Kang & Viswanathan", year: 2010, href: "dealer-inventory-and-prices.html#hameed-kang-viswanathan-2010"},
    {title: "Evaporating Liquidity", authors: "Nagel", year: 2012, href: "dealer-inventory-and-prices.html#nagel-2012"},
  ],
};
