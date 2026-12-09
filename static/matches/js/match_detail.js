(() => {
  const openButton = document.getElementById("open-print-modal");
  const modal = document.getElementById("print-modal");
  const closeButton = document.getElementById("close-print-modal");
  const confirmButton = document.getElementById("confirm-print");
  const includeNumbers = document.getElementById("include-player-numbers");
  const includeRegistration = document.getElementById("include-registration");
  const financialError = document.getElementById("financial-error");
  const summaryUrl = document.currentScript?.dataset.summaryUrl;
  let summarySequence = 0;

  const renderSummary = (id, account) => {
    const target = document.getElementById(id);
    if (!target) return;
    target.replaceChildren();
    if (!account) return;
    const format = (amount) => Number(amount).toLocaleString("es-BO", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    });
    target.append(document.createTextNode(
      `Inscripción: Bs ${format(account.amount)} | Pagado: Bs ${format(account.paid)} | Saldo: Bs ${format(account.balance)} `,
    ));
    const status = document.createElement("strong");
    status.style.color = account.status === "PAGADO" ? "#146c43" : account.status === "PARCIAL" ? "#997404" : "#b02a37";
    status.textContent = `(${account.status})`;
    target.append(status);
  };

  const refreshSummary = async () => {
    const sequence = ++summarySequence;
    try {
      const response = await fetch(summaryUrl, { credentials: "same-origin", cache: "no-store" });
      if (!response.ok || !(response.headers.get("content-type") || "").includes("application/json")) {
        throw new Error(`HTTP ${response.status}`);
      }
      const data = await response.json();
      if (sequence !== summarySequence) return false;
      renderSummary("home-financial-summary", data.home);
      renderSummary("away-financial-summary", data.away);
      financialError.classList.add("d-none");
      return true;
    } catch (error) {
      if (sequence !== summarySequence) return false;
      console.error("No se pudo actualizar el resumen financiero.", error);
      financialError.textContent = "No se pudo actualizar el resumen financiero. Inténtalo nuevamente antes de imprimir.";
      financialError.classList.remove("d-none");
      return false;
    }
  };

  if (financialError && summaryUrl) {
    window.setInterval(() => {
      if (modal.classList.contains("d-none")) refreshSummary();
    }, 15000);
  }

  if (!openButton || !modal || !closeButton || !confirmButton || !includeNumbers) return;

  const closeModal = () => {
    modal.classList.add("d-none");
    modal.classList.remove("d-flex");
    modal.setAttribute("aria-hidden", "true");
    openButton.focus();
  };

  openButton.addEventListener("click", () => {
    modal.classList.remove("d-none");
    modal.classList.add("d-flex");
    modal.setAttribute("aria-hidden", "false");
    includeNumbers.focus();
  });

  closeButton.addEventListener("click", closeModal);
  modal.addEventListener("click", (event) => {
    if (event.target === modal) closeModal();
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !modal.classList.contains("d-none")) closeModal();
  });
  confirmButton.addEventListener("click", async () => {
    if (financialError && summaryUrl) {
      confirmButton.disabled = true;
      const updated = await refreshSummary();
      confirmButton.disabled = false;
      if (!updated) return;
    }
    document.body.classList.toggle("print-without-player-numbers", !includeNumbers.checked);
    if (includeRegistration) {
      document.body.classList.toggle("print-without-registration", !includeRegistration.checked);
    }
    modal.classList.add("d-none");
    modal.classList.remove("d-flex");
    modal.setAttribute("aria-hidden", "true");
    window.print();
  });
})();
