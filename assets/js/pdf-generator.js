// Resolve the print layout URL honouring Jekyll's baseurl.
// The buttons carry data-print-url="{{ '/print' | relative_url }}" (see _layouts/default.html);
// a hardcoded "/print" breaks on project sites such as https://<user>.github.io/online-cv/.
function getPrintURL() {
  const btn = document.querySelector("[data-print-url]");
  const path = (btn && btn.dataset.printUrl) || "print";
  return new URL(path, window.location.href).href;
}

function print() {
  const printWindow = window.open(getPrintURL(), "_blank");
  if (!printWindow) {
    // Popup blocked: fall back to navigating in the same tab.
    window.location.href = getPrintURL();
    return;
  }
  const doPrint = function () {
    printWindow.print();
    // Close the print window after a delay
    setTimeout(() => printWindow.close(), 500);
  };
  // onload may already have fired, so handle both cases.
  if (printWindow.document.readyState === "complete") {
    doPrint();
  } else {
    printWindow.addEventListener("load", doPrint);
  }
}

function generatePDF() {
  // Get the print layout URL
  const printURL = getPrintURL();

  // Fetch the print layout content
  fetch(printURL)
    .then((response) => response.text())
    .then((html) => {
      // Create a temporary container
      const container = document.createElement("div");
      container.innerHTML = html;

      // Get name from the DOM (as defined in data.yml)
      const name = document.querySelector(".name").textContent;
      // Format filename: replace spaces with underscores and append _resume.pdf
      const filename = `${name.replace(/\s+/g, "_")}_Resume.pdf`;

      // Configure pdf options
      const opt = {
        margin: 10,
        filename: filename,
        image: { type: "jpeg", quality: 0.98 },
        html2canvas: {
          scale: 2,
          useCORS: true,
          letterRendering: true,
        },
        jsPDF: {
          unit: "mm",
          format: "a4",
          orientation: "portrait",
        },
      };

      // Generate PDF
      html2pdf()
        .set(opt)
        .from(container)
        .save()
        .catch((err) => console.error("Error generating PDF:", err));
    })
    .catch((err) => console.error("Error fetching print layout:", err));
}
