document.querySelectorAll("[data-quarterfinal-arrangement]").forEach(function (form) {
  const selects = Array.from(form.querySelectorAll("[data-quarterfinal-team-select]"));
  const submitButton = form.querySelector('button[type="submit"]');
  const feedback = form.querySelector("[data-quarterfinal-arrangement-feedback]");

  function validateAssignments() {
    const selectedValues = selects.map(function (select) {
      return select.value;
    });
    const allTeamsAssignedOnce = selectedValues.length === 8
      && selectedValues.every(Boolean)
      && new Set(selectedValues).size === 8;

    if (feedback) {
      feedback.textContent = allTeamsAssignedOnce
        ? ""
        : "Asegúrate de que cada equipo aparezca una sola vez.";
    }
    if (submitButton) {
      submitButton.disabled = !allTeamsAssignedOnce;
    }
  }

  selects.forEach(function (select) {
    select.addEventListener("change", validateAssignments);
  });
  validateAssignments();
});
