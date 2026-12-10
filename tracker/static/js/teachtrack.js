
document.addEventListener("DOMContentLoaded", () => {

  const $ = (selector, root = document) =>
    root.querySelector(selector);

  const $$ = (selector, root = document) =>
    [...root.querySelectorAll(selector)];

  const sidebar = $("#sidebar");
  const backdrop = $("#modalBackdrop");
  const modal = $(".modal", backdrop);
  const toast = $("#toast");
  const quickForm = $("#quickForm");

  let toastTimer;
  let previousFocus = null;

  const todayDate = $("#todayDate");

  if (todayDate) {
    const today = new Date();

    todayDate.textContent = today.toLocaleDateString("en-US", {
      weekday: "long",
      year: "numeric",
      month: "long",
      day: "numeric"
    });
  }

  function showToast(message) {

    if (!toast) return;

    toast.textContent = message;
    toast.classList.add("show");

    clearTimeout(toastTimer);

    toastTimer = setTimeout(() => {
      toast.classList.remove("show");
    }, 2800);

  }

  const menuToggle = $("#menuToggle");

  function closeSidebar() {
    sidebar?.classList.remove("open");
    menuToggle?.setAttribute("aria-expanded", "false");
  }

  menuToggle?.addEventListener("click", () => {

    const isOpen = sidebar?.classList.toggle("open");

    menuToggle.setAttribute(
      "aria-expanded",
      String(Boolean(isOpen))
    );

  });

  $$(".nav-link").forEach(link => {
    link.addEventListener("click", closeSidebar);
  });

  const modalTitles = {
    quickAdd: "Create something new",
    lessonModal: "Create lesson plan",
    assessmentModal: "Create assessment",
    subjectModal: "Add a subject",
    studentModal: "Add a student"
  };

  function openModal(title) {

    if (!backdrop) return;

    previousFocus = document.activeElement;

    const modalTitle = $("#modalTitle");
    const itemName = $("#itemName");

    if (modalTitle) {
      modalTitle.textContent = title;
    }

    backdrop.classList.add("open");
    backdrop.setAttribute("aria-hidden", "false");

    itemName?.focus();

  }

  function closeModal() {

    if (!backdrop?.classList.contains("open")) return;

    backdrop.classList.remove("open");
    backdrop.setAttribute("aria-hidden", "true");

    quickForm?.reset();

    previousFocus?.focus();
    previousFocus = null;

  }

  $$("[data-modal]").forEach(button => {

    button.addEventListener("click", () => {

      const title =
        modalTitles[button.dataset.modal] ||
        "Create new item";

      openModal(title);

    });

  });

  $("#closeModal")?.addEventListener("click", closeModal);
  $("#cancelModal")?.addEventListener("click", closeModal);

  backdrop?.addEventListener("click", event => {

    if (event.target === backdrop) {
      closeModal();
    }

  });

  document.addEventListener("keydown", event => {

    if (!backdrop?.classList.contains("open")) return;

    if (event.key === "Escape") {
      event.preventDefault();
      closeModal();
      return;
    }

    if (event.key === "Tab" && modal) {

      const focusableElements = $$(
        'button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), a[href], [tabindex]:not([tabindex="-1"])',
        modal
      );

      if (focusableElements.length === 0) {
        event.preventDefault();
        modal.focus();
        return;
      }

      const firstElement = focusableElements[0];
      const lastElement = focusableElements[focusableElements.length - 1];

      if (event.shiftKey && document.activeElement === firstElement) {
        event.preventDefault();
        lastElement.focus();
      } else if (
        !event.shiftKey &&
        document.activeElement === lastElement
      ) {
        event.preventDefault();
        firstElement.focus();
      }

    }

  });


  quickForm?.addEventListener("submit", event => {

    event.preventDefault();

    const name = $("#itemName")?.value.trim();

    if (!name) return;

    closeModal();

    showToast(`Demo only: "${name}" was not saved.`);

  });

  $$("[data-toast]").forEach(button => {

    button.addEventListener("click", () => {
      showToast(button.dataset.toast);
    });

  });

  $$("[data-page-link]").forEach(button => {

    button.addEventListener("click", () => {

      const page = button.dataset.pageLink;

      showToast(`${page} view selected (demo).`);

    });

  });

  $("#notifications")?.addEventListener("click", () => {

    showToast("You're all caught up on notifications.");

  });


  $("#profileMenu")?.addEventListener("click", () => {

    showToast("Profile settings are ready to connect.");

  });


  const studentBackdrop = $("#studentModalBackdrop");

  function openStudentModal() {
    if (!studentBackdrop) return;

    studentBackdrop.classList.add("open");
    studentBackdrop.setAttribute("aria-hidden", "false");

    $("#id_student_id")?.focus();
  }

  function closeStudentModal() {
    if (!studentBackdrop) return;

    studentBackdrop.classList.remove("open");
    studentBackdrop.setAttribute("aria-hidden", "true");
  }

  $("#openStudentModal")?.addEventListener("click", openStudentModal);
  $("#openStudentModalEmpty")?.addEventListener("click", openStudentModal);

  $("#closeStudentModal")?.addEventListener("click", closeStudentModal);
  $("#cancelStudentModal")?.addEventListener("click", closeStudentModal);

  studentBackdrop?.addEventListener("click", event => {
    if (event.target === studentBackdrop) {
      closeStudentModal();
    }
  });

  document.addEventListener("keydown", event => {
    if (
      event.key === "Escape" &&
      studentBackdrop?.classList.contains("open")
    ) {
      closeStudentModal();
    }
  });

  // Subjects page modals
  function connectModal(backdropId, openIds, closeIds) {
    const backdrop = $(backdropId);
    if (!backdrop) return;
    const open = () => { backdrop.classList.add("open"); backdrop.setAttribute("aria-hidden", "false"); };
    const close = () => { backdrop.classList.remove("open"); backdrop.setAttribute("aria-hidden", "true"); };
    openIds.forEach(id => $(id)?.addEventListener("click", open));
    closeIds.forEach(id => $(id)?.addEventListener("click", close));
    backdrop.addEventListener("click", event => { if (event.target === backdrop) close(); });
    document.addEventListener("keydown", event => { if (event.key === "Escape" && backdrop.classList.contains("open")) close(); });
  }

  connectModal("#subjectModalBackdrop", ["#openSubjectModal", "#openSubjectModalEmpty"], ["#closeSubjectModal"]);
  connectModal("#assignmentModalBackdrop", ["#openAssignmentModal", "#openAssignmentModalEmpty"], ["#closeAssignmentModal", "#cancelAssignmentModal"]);


  const lessonPlanBackdrop = $("#lessonPlanModalBackdrop");

  function openLessonPlanModal() {
    if (!lessonPlanBackdrop) return;
    lessonPlanBackdrop.classList.add("open");
    lessonPlanBackdrop.setAttribute("aria-hidden", "false");
    $("#id_title")?.focus();
  }

  function closeLessonPlanModal() {
    if (!lessonPlanBackdrop) return;
    lessonPlanBackdrop.classList.remove("open");
    lessonPlanBackdrop.setAttribute("aria-hidden", "true");
  }

  $("#openLessonModal")?.addEventListener("click", openLessonPlanModal);
  $("#openLessonModalEmpty")?.addEventListener("click", openLessonPlanModal);
  $("#closeLessonPlanModal")?.addEventListener("click", closeLessonPlanModal);

  lessonPlanBackdrop?.addEventListener("click", event => {
    if (event.target === lessonPlanBackdrop) {
      closeLessonPlanModal();
    }
  });

  document.addEventListener("keydown", event => {
    if (
      event.key === "Escape" &&
      lessonPlanBackdrop?.classList.contains("open")
    ) {
      closeLessonPlanModal();
    }
  });



  const assessmentBackdrop = $("#assessmentModalBackdrop");

  function openAssessmentModal() {
    if (!assessmentBackdrop) return;
    assessmentBackdrop.classList.add("open");
    assessmentBackdrop.setAttribute("aria-hidden", "false");
    $("#id_title")?.focus();
  }

  function closeAssessmentModal() {
    if (!assessmentBackdrop) return;
    assessmentBackdrop.classList.remove("open");
    assessmentBackdrop.setAttribute("aria-hidden", "true");
  }

  $("#openAssessmentModal")?.addEventListener("click", openAssessmentModal);
  $("#openAssessmentModalEmpty")?.addEventListener("click", openAssessmentModal);
  $("#closeAssessmentModal")?.addEventListener("click", closeAssessmentModal);

  assessmentBackdrop?.addEventListener("click", event => {
    if (event.target === assessmentBackdrop) closeAssessmentModal();
  });

  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && assessmentBackdrop?.classList.contains("open")) {
      closeAssessmentModal();
    }
  });


});
