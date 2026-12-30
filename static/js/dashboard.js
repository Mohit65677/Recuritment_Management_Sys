// Dashboard JavaScript - Chart.js initialization is handled inline in the template

// Toggle sidebar on mobile
document.addEventListener("DOMContentLoaded", function () {
    var toggler = document.querySelector(".navbar-toggler");
    var sidebar = document.getElementById("sidebar");

    if (toggler && sidebar) {
        toggler.addEventListener("click", function (e) {
            e.stopPropagation();
            sidebar.classList.toggle("active");
        });

        // Close sidebar when clicking outside
        document.addEventListener("click", function (e) {
            if (
                sidebar.classList.contains("active") &&
                !sidebar.contains(e.target) &&
                !toggler.contains(e.target)
            ) {
                sidebar.classList.remove("active");
            }
        });
    }
});
