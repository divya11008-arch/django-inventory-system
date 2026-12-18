/**
 * Apex Inventory Management System - Global JavaScript
 */

document.addEventListener('DOMContentLoaded', function () {
    // 1. Mobile Sidebar Toggle
    const sidebarToggle = document.getElementById('sidebarToggle');
    const sidebar = document.getElementById('sidebar');
    const overlay = document.getElementById('sidebarOverlay');

    if (sidebarToggle && sidebar) {
        sidebarToggle.addEventListener('click', function () {
            sidebar.classList.toggle('show');
            if (overlay) overlay.classList.toggle('show');
        });
    }

    if (overlay) {
        overlay.addEventListener('click', function () {
            sidebar.classList.remove('show');
            overlay.classList.remove('show');
        });
    }

    // 2. Initialize Bootstrap Tooltips & Popovers
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });

    // 3. Auto-hide alerts after 5 seconds
    setTimeout(function () {
        const alerts = document.querySelectorAll('.alert-dismissible');
        alerts.forEach(function (alert) {
            const bsAlert = bootstrap.Alert.getInstance(alert);
            if (bsAlert) bsAlert.close();
        });
    }, 5000);

    // 4. Global Dynamic Row Calculation for Purchases & Sales Forms
    initDynamicInvoiceRows();
});

function initDynamicInvoiceRows() {
    const tableBody = document.getElementById('invoiceItemsBody');
    const addRowBtn = document.getElementById('addInvoiceRowBtn');

    if (!tableBody || !addRowBtn) return;

    // Recalculate row subtotal and grand total
    function calculateTotals() {
        let grandTotal = 0;
        let totalItems = 0;

        const rows = tableBody.querySelectorAll('tr.item-row');
        rows.forEach(function (row) {
            const qtyInput = row.querySelector('.item-qty');
            const priceInput = row.querySelector('.item-price');
            const subtotalText = row.querySelector('.item-subtotal');

            const qty = parseFloat(qtyInput ? qtyInput.value : 0) || 0;
            const price = parseFloat(priceInput ? priceInput.value : 0) || 0;
            const subtotal = qty * price;

            if (subtotalText) {
                subtotalText.innerText = '₹' + subtotal.toFixed(2);
            }

            grandTotal += subtotal;
            if (qty > 0) totalItems += qty;
        });

        const grandTotalElem = document.getElementById('grandTotalDisplay');
        const totalItemsElem = document.getElementById('totalItemsDisplay');

        if (grandTotalElem) grandTotalElem.innerText = '₹' + grandTotal.toFixed(2);
        if (totalItemsElem) totalItemsElem.innerText = totalItems;
    }

    // Attach change listeners to select product
    function attachRowEvents(row) {
        const prodSelect = row.querySelector('.item-product-select');
        const qtyInput = row.querySelector('.item-qty');
        const priceInput = row.querySelector('.item-price');
        const removeBtn = row.querySelector('.btn-remove-row');

        if (prodSelect) {
            prodSelect.addEventListener('change', function () {
                const prodId = this.value;
                if (!prodId) return;

                // Lookup product price and stock via API
                fetch(`/products/api/${prodId}/lookup/`)
                    .then(response => response.json())
                    .then(data => {
                        // Check if on Purchase form vs Sale form
                        const isPurchaseForm = document.getElementById('isPurchaseForm');
                        if (isPurchaseForm) {
                            priceInput.value = data.purchase_price;
                        } else {
                            priceInput.value = data.selling_price;
                            // Show stock info badge
                            const stockBadge = row.querySelector('.stock-avail-badge');
                            if (stockBadge) {
                                stockBadge.innerText = `In Stock: ${data.current_quantity} ${data.unit}`;
                                if (data.current_quantity <= 0) {
                                    stockBadge.className = 'stock-avail-badge text-danger small';
                                } else {
                                    stockBadge.className = 'stock-avail-badge text-success small';
                                }
                            }
                        }
                        calculateTotals();
                    })
                    .catch(err => console.error("Error looking up product:", err));
            });
        }

        if (qtyInput) qtyInput.addEventListener('input', calculateTotals);
        if (priceInput) priceInput.addEventListener('input', calculateTotals);

        if (removeBtn) {
            removeBtn.addEventListener('click', function () {
                const rowCount = tableBody.querySelectorAll('tr.item-row').length;
                if (rowCount > 1) {
                    row.remove();
                    calculateTotals();
                } else {
                    alert("A transaction must contain at least one product row.");
                }
            });
        }
    }

    // Attach to existing rows
    tableBody.querySelectorAll('tr.item-row').forEach(attachRowEvents);

    // Add row button
    addRowBtn.addEventListener('click', function () {
        const firstRow = tableBody.querySelector('tr.item-row');
        if (!firstRow) return;

        const newRow = firstRow.cloneNode(true);
        // Reset inputs
        const select = newRow.querySelector('.item-product-select');
        if (select) select.selectedIndex = 0;

        const qty = newRow.querySelector('.item-qty');
        if (qty) qty.value = 1;

        const price = newRow.querySelector('.item-price');
        if (price) price.value = '0.00';

        const subtotal = newRow.querySelector('.item-subtotal');
        if (subtotal) subtotal.innerText = '₹0.00';

        const stockBadge = newRow.querySelector('.stock-avail-badge');
        if (stockBadge) stockBadge.innerText = '';

        tableBody.appendChild(newRow);
        attachRowEvents(newRow);
        calculateTotals();
    });

    calculateTotals();
}
