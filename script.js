/* ============================================================
   ExpenseFlow — Real-Time Financial Analytics & UI Interactivity
   ============================================================ */

document.addEventListener("DOMContentLoaded", () => {
    initTheme();
    renderDonutChart(window.INITIAL_CATEGORIES || {});
    renderTrendChart(window.INITIAL_TIMELINE || []);
    initMobileMenu();
    initScrollSpy();
    initProgressBars();
});

/* ============================================================
   THEME SWITCHER (DARK / LIGHT MODE)
   ============================================================ */
function initTheme() {
    const themeBtn = document.getElementById("theme-toggle");
    const themeLabel = document.getElementById("theme-label-text");
    const themeIcon = document.getElementById("theme-icon-indicator");
    const savedTheme = localStorage.getItem("expenseflow-theme") || "dark";

    applyTheme(savedTheme);

    if (themeBtn) {
        themeBtn.addEventListener("click", () => {
            const currentTheme = document.documentElement.getAttribute("data-theme") || "dark";
            const newTheme = currentTheme === "dark" ? "light" : "dark";
            applyTheme(newTheme);
            localStorage.setItem("expenseflow-theme", newTheme);
            showToast(newTheme === "dark" ? "Dark mode activated" : "Light mode activated");
        });
    }

    function applyTheme(theme) {
        document.documentElement.setAttribute("data-theme", theme);
        if (themeLabel) {
            themeLabel.textContent = theme === "dark" ? "Dark Mode" : "Light Mode";
        }
        if (themeIcon) {
            themeIcon.innerHTML = theme === "dark"
                ? '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"></path></svg>'
                : '<svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>';
        }
    }
}

/* ============================================================
   REAL-TIME SVG TREND CHART (DAILY EXPENDITURE CURVE)
   ============================================================ */
function renderTrendChart(timeline) {
    const svg = document.getElementById("trend-svg");
    const tooltip = document.getElementById("chart-tooltip");
    if (!svg) return;

    // Clear previous dynamic elements (preserve defs)
    const defs = svg.querySelector("defs");
    svg.innerHTML = "";
    if (defs) svg.appendChild(defs);

    const width = 500;
    const height = 200;
    const paddingLeft = 45;
    const paddingRight = 20;
    const paddingTop = 20;
    const paddingBottom = 30;

    const chartW = width - paddingLeft - paddingRight;
    const chartH = height - paddingTop - paddingBottom;

    if (!timeline || timeline.length === 0) {
        const text = document.createElementNS("http://www.w3.org/2000/svg", "text");
        text.setAttribute("x", width / 2);
        text.setAttribute("y", height / 2);
        text.setAttribute("text-anchor", "middle");
        text.setAttribute("fill", "var(--text-muted)");
        text.setAttribute("font-size", "13");
        text.textContent = "No expenditure data recorded for this period";
        svg.appendChild(text);
        return;
    }

    // Determine max value for scale
    const amounts = timeline.map(t => t.amount);
    const maxVal = Math.max(...amounts, 100);
    const yMax = Math.ceil(maxVal * 1.15);

    // Draw horizontal grid lines & Y labels
    const gridSteps = 3;
    for (let i = 0; i <= gridSteps; i++) {
        const stepVal = (yMax / gridSteps) * i;
        const yPos = height - paddingBottom - (chartH / gridSteps) * i;

        // Line
        const line = document.createElementNS("http://www.w3.org/2000/svg", "line");
        line.setAttribute("x1", paddingLeft);
        line.setAttribute("x2", width - paddingRight);
        line.setAttribute("y1", yPos);
        line.setAttribute("y2", yPos);
        line.setAttribute("class", "chart-grid-line");
        svg.appendChild(line);

        // Text
        const text = document.createElementNS("http://www.w3.org/2000/svg", "text");
        text.setAttribute("x", paddingLeft - 8);
        text.setAttribute("y", yPos + 3);
        text.setAttribute("text-anchor", "end");
        text.setAttribute("class", "chart-axis-text");
        text.textContent = `₹${stepVal >= 1000 ? (stepVal / 1000).toFixed(1) + 'k' : Math.round(stepVal)}`;
        svg.appendChild(text);
    }

    // Compute coordinate points
    const points = [];
    const stepX = timeline.length > 1 ? chartW / (timeline.length - 1) : chartW / 2;

    timeline.forEach((item, idx) => {
        const x = timeline.length > 1 ? paddingLeft + idx * stepX : paddingLeft + chartW / 2;
        const y = height - paddingBottom - (item.amount / yMax) * chartH;
        points.push({ x, y, data: item });
    });

    // Build polyline points string & area polygon string
    let pathD = `M ${points[0].x} ${points[0].y}`;
    for (let i = 1; i < points.length; i++) {
        pathD += ` L ${points[i].x} ${points[i].y}`;
    }

    const areaD = `${pathD} L ${points[points.length - 1].x} ${height - paddingBottom} L ${points[0].x} ${height - paddingBottom} Z`;

    // 1. Shaded area under curve
    const areaPath = document.createElementNS("http://www.w3.org/2000/svg", "path");
    areaPath.setAttribute("d", areaD);
    areaPath.setAttribute("class", "trend-area");
    svg.appendChild(areaPath);

    // 2. Stroke line
    const strokePath = document.createElementNS("http://www.w3.org/2000/svg", "path");
    strokePath.setAttribute("d", pathD);
    strokePath.setAttribute("class", "trend-line");
    svg.appendChild(strokePath);

    // 3. Interactive Data points & X-axis labels
    points.forEach((pt) => {
        // Circle dot
        const circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
        circle.setAttribute("cx", pt.x);
        circle.setAttribute("cy", pt.y);
        circle.setAttribute("r", "4.5");
        circle.setAttribute("class", "trend-dot");

        circle.addEventListener("mouseenter", (e) => {
            if (tooltip) {
                tooltip.style.display = "block";
                tooltip.style.left = `${(pt.x / width) * 100}%`;
                tooltip.style.top = `${(pt.y / height) * 100}%`;
                tooltip.innerHTML = `<strong>${pt.data.date}</strong><br/>Spend: ₹${pt.data.amount.toFixed(2)}`;
            }
        });

        circle.addEventListener("mouseleave", () => {
            if (tooltip) tooltip.style.display = "none";
        });

        svg.appendChild(circle);

        // X-axis label (show for select points if many)
        const labelText = document.createElementNS("http://www.w3.org/2000/svg", "text");
        labelText.setAttribute("x", pt.x);
        labelText.setAttribute("y", height - paddingBottom + 18);
        labelText.setAttribute("text-anchor", "middle");
        labelText.setAttribute("class", "chart-axis-text");
        labelText.textContent = pt.data.label;
        svg.appendChild(labelText);
    });
}

/* ============================================================
   INTERACTIVE CATEGORY DONUT CHART
   ============================================================ */
function renderDonutChart(categoriesData) {
    const svg = document.getElementById("category-donut");
    if (!svg) return;

    // Keep the center background ring
    const baseCircle = svg.querySelector("circle");
    svg.innerHTML = "";
    if (baseCircle) svg.appendChild(baseCircle);

    const colors = [
        "#6366F1", "#0EA5E9", "#EC4899", "#F59E0B",
        "#8B5CF6", "#10B981", "#EF4444", "#64748B"
    ];

    const catRows = document.querySelectorAll("#category-mini-list .cat-row");
    if (!catRows.length) return;

    let accumulatedPct = 0;

    catRows.forEach((row, idx) => {
        const pct = parseFloat(row.getAttribute("data-pct")) || 0;
        const catName = row.getAttribute("data-cat") || "";
        if (pct <= 0) return;

        const circle = document.createElementNS("http://www.w3.org/2000/svg", "circle");
        circle.setAttribute("cx", "18");
        circle.setAttribute("cy", "18");
        circle.setAttribute("r", "15.91549430918954");
        circle.setAttribute("fill", "transparent");
        circle.setAttribute("stroke", colors[idx % colors.length]);
        circle.setAttribute("stroke-width", "3.5");
        circle.setAttribute("stroke-dasharray", `${pct} ${100 - pct}`);
        circle.setAttribute("stroke-dashoffset", `${100 - accumulatedPct}`);
        circle.setAttribute("class", "donut-segment");
        circle.style.transition = "all 0.3s cubic-bezier(0.16, 1, 0.3, 1)";
        circle.style.cursor = "pointer";

        // Interactive hover linkage
        circle.addEventListener("mouseenter", () => {
            circle.setAttribute("stroke-width", "4.8");
            row.style.background = "var(--bg-surface-elevated)";
            row.style.transform = "translateX(6px)";
        });

        circle.addEventListener("mouseleave", () => {
            circle.setAttribute("stroke-width", "3.5");
            row.style.background = "";
            row.style.transform = "";
        });

        row.addEventListener("mouseenter", () => {
            circle.setAttribute("stroke-width", "4.8");
        });

        row.addEventListener("mouseleave", () => {
            circle.setAttribute("stroke-width", "3.5");
        });

        svg.appendChild(circle);
        accumulatedPct += pct;
    });
}

/* ============================================================
   EDIT EXPENSE MODAL (NEW FEATURE)
   ============================================================ */
function openEditModal(id, desc, category, amount, date, method, notes) {
    const modal = document.getElementById("edit-expense-modal");
    const form = document.getElementById("edit-expense-form");
    if (!modal || !form) return;

    form.action = `/edit/${id}`;
    document.getElementById("edit-desc").value = desc || "";
    document.getElementById("edit-category").value = category || "Other";
    document.getElementById("edit-amount").value = amount || "";
    document.getElementById("edit-date").value = date || "";
    document.getElementById("edit-payment").value = method || "UPI";
    document.getElementById("edit-notes").value = notes || "";

    modal.classList.add("active");
    setTimeout(() => document.getElementById("edit-desc").focus(), 100);
}

function closeEditModal() {
    const modal = document.getElementById("edit-expense-modal");
    if (modal) modal.classList.remove("active");
}

/* ============================================================
   BUDGET & CATEGORY MODALS
   ============================================================ */
function openBudgetModal() {
    const modal = document.getElementById("budget-modal");
    if (modal) {
        modal.classList.add("active");
        const input = document.getElementById("modal-budget-input");
        if (input) setTimeout(() => input.focus(), 100);
    }
}

function closeBudgetModal() {
    const modal = document.getElementById("budget-modal");
    if (modal) modal.classList.remove("active");
}

function setModalBudget(val) {
    const input = document.getElementById("modal-budget-input");
    if (input) {
        input.value = val;
        input.focus();
    }
}

function openCategoryBudgetModal(targetCat) {
    const modal = document.getElementById("category-budget-modal");
    if (modal) {
        modal.classList.add("active");
        if (targetCat) {
            const input = document.getElementById(`cat_budget_${targetCat}`);
            if (input) {
                setTimeout(() => {
                    input.focus();
                    input.select();
                }, 100);
            }
        }
    }
}

function closeCategoryBudgetModal() {
    const modal = document.getElementById("category-budget-modal");
    if (modal) modal.classList.remove("active");
}

function initProgressBars() {
    const fills = document.querySelectorAll(".progress-bar-fill, .cat-progress-fill, .s-budget-fill");
    fills.forEach(fill => {
        const targetWidth = fill.style.width;
        if (targetWidth && targetWidth !== "0%") {
            fill.style.width = "0%";
            requestAnimationFrame(() => {
                setTimeout(() => {
                    fill.style.width = targetWidth;
                }, 40);
            });
        }
    });
}

// Global modal dismiss listeners
window.addEventListener("click", (e) => {
    const budgetModal = document.getElementById("budget-modal");
    const catModal = document.getElementById("category-budget-modal");
    const editModal = document.getElementById("edit-expense-modal");

    if (e.target === budgetModal) closeBudgetModal();
    if (e.target === catModal) closeCategoryBudgetModal();
    if (e.target === editModal) closeEditModal();
});

window.addEventListener("keydown", (e) => {
    if (e.key === "Escape") {
        closeBudgetModal();
        closeCategoryBudgetModal();
        closeEditModal();
    }
});

/* ============================================================
   DATE FILTER PRESETS (7 DAYS, 30 DAYS, ALL)
   ============================================================ */
function applyFilter(filterKey) {
    window.location.href = `/?month=${filterKey}`;
}

/* ============================================================
   QUICK ENTRY CHIPS (AMOUNT & DESCRIPTION)
   ============================================================ */
function addAmount(val) {
    const input = document.getElementById("exp-amount");
    if (input) {
        const current = parseFloat(input.value) || 0;
        input.value = (current + val).toFixed(2);
        input.dispatchEvent(new Event("input"));
    }
}

function quickFillDesc(desc, category) {
    const descInput = document.getElementById("exp-desc");
    const catSelect = document.getElementById("exp-category");
    if (descInput) descInput.value = desc;
    if (catSelect && category) {
        catSelect.value = category;
    }
    const amtInput = document.getElementById("exp-amount");
    if (amtInput && !amtInput.value) {
        amtInput.focus();
    }
}

/* ============================================================
   LIVE TRANSACTION FILTERING & SORTING
   ============================================================ */
function filterTransactions() {
    const searchInput = document.getElementById("search-transactions");
    const categorySelect = document.getElementById("filter-category");
    const query = searchInput ? searchInput.value.toLowerCase().trim() : "";
    const selectedCategory = categorySelect ? categorySelect.value : "ALL";

    const rows = document.querySelectorAll("#transactions-tbody .tx-row");
    let visibleCount = 0;
    let visibleTotal = 0;

    rows.forEach(row => {
        const desc = row.getAttribute("data-desc") || "";
        const cat = row.getAttribute("data-cat") || "";
        const amtStr = row.getAttribute("data-amount") || "0";
        const notes = (row.getAttribute("data-notes") || "").toLowerCase();
        const amt = parseFloat(amtStr) || 0;

        const matchesQuery = !query || desc.includes(query) || notes.includes(query) || amtStr.includes(query) || cat.toLowerCase().includes(query);
        const matchesCategory = (selectedCategory === "ALL") || (cat === selectedCategory);

        if (matchesQuery && matchesCategory) {
            row.style.display = "";
            visibleCount++;
            visibleTotal += amt;
        } else {
            row.style.display = "none";
        }
    });

    // Update count badge
    const badge = document.getElementById("record-count-badge");
    if (badge) {
        badge.textContent = `${visibleCount} transaction${visibleCount === 1 ? '' : 's'}`;
    }

    // Toggle empty state
    const noResults = document.getElementById("no-search-results");
    if (noResults) {
        noResults.style.display = visibleCount === 0 ? "block" : "none";
    }
}

function sortTransactions() {
    const sortSelect = document.getElementById("sort-order");
    const tbody = document.getElementById("transactions-tbody");
    if (!sortSelect || !tbody) return;

    const sortType = sortSelect.value;
    const rows = Array.from(tbody.querySelectorAll(".tx-row"));

    rows.sort((a, b) => {
        const dateA = a.getAttribute("data-date") || "";
        const dateB = b.getAttribute("data-date") || "";
        const amtA = parseFloat(a.getAttribute("data-amount")) || 0;
        const amtB = parseFloat(b.getAttribute("data-amount")) || 0;

        switch (sortType) {
            case "date-desc":
                return dateB.localeCompare(dateA);
            case "date-asc":
                return dateA.localeCompare(dateB);
            case "amount-high":
                return amtB - amtA;
            case "amount-low":
                return amtA - amtB;
            default:
                return 0;
        }
    });

    rows.forEach(row => tbody.appendChild(row));
}

/* ============================================================
   MOBILE MENU & SCROLL NAVIGATION
   ============================================================ */
function initMobileMenu() {
    const menuBtn = document.getElementById("mobile-menu-toggle");
    const sidebar = document.getElementById("main-sidebar");

    if (menuBtn && sidebar) {
        menuBtn.addEventListener("click", () => {
            sidebar.classList.toggle("open");
        });

        document.querySelectorAll(".nav-item").forEach(item => {
            item.addEventListener("click", () => {
                if (window.innerWidth <= 900) {
                    sidebar.classList.remove("open");
                }
            });
        });
    }
}

function initScrollSpy() {
    const sections = ["dashboard", "analytics", "recurring-bills", "budget-center", "add-expense", "transactions"];
    const navItems = {
        "dashboard": document.getElementById("nav-dashboard"),
        "analytics": document.getElementById("nav-analytics"),
        "recurring-bills": document.getElementById("nav-recurring"),
        "budget-center": document.getElementById("nav-budget"),
        "add-expense": document.getElementById("nav-add"),
        "transactions": document.getElementById("nav-transactions")
    };

    window.addEventListener("scroll", () => {
        let current = "";
        sections.forEach(id => {
            const section = document.getElementById(id);
            if (section) {
                const rect = section.getBoundingClientRect();
                if (rect.top <= 160 && rect.bottom >= 160) {
                    current = id;
                }
            }
        });

        if (current) {
            Object.keys(navItems).forEach(id => {
                if (navItems[id]) {
                    if (id === current) {
                        navItems[id].classList.add("active");
                    } else {
                        navItems[id].classList.remove("active");
                    }
                }
            });
        }
    }, { passive: true });
}

/* ============================================================
   TOAST NOTIFICATION HELPER
   ============================================================ */
function showToast(message) {
    const container = document.getElementById("toast-container");
    if (!container) return;

    const toast = document.createElement("div");
    toast.className = "toast";
    toast.textContent = message;
    container.appendChild(toast);

    setTimeout(() => {
        toast.style.opacity = "0";
        toast.style.transform = "translateY(10px)";
        toast.style.transition = "all 0.3s ease";
        setTimeout(() => toast.remove(), 300);
    }, 2800);
}
