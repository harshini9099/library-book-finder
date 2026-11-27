// Show this shortcut only when JavaScript can clear the field and focus it.
const search = document.querySelector("#q");
const clearSearch = document.querySelector("#clear-search");

function updateClearButton() {
  clearSearch.hidden = search.value.length === 0;
}

if (search && clearSearch) {
search.addEventListener("input", updateClearButton);
clearSearch.addEventListener("click", () => {
  search.value = "";
  search.focus();
  updateClearButton();
});
updateClearButton();

}
