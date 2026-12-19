for (const table of document.querySelectorAll('.table-wrap table')) {
  const headings = table.querySelectorAll('thead th');
  if (headings.length < 3) continue;
  for (const cell of table.querySelectorAll('tbody td')) {
    cell.dataset.label = headings[cell.cellIndex].textContent;
  }
  table.classList.add('responsive-table');
}
