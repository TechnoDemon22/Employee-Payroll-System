// ============================================================================
// EMPLOYEE PAYROLL SYSTEM - JAVASCRIPT HELPERS
// ============================================================================

document.addEventListener('DOMContentLoaded', function () {
    // 1. Auto dismiss alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(function (alert) {
        setTimeout(function () {
            alert.style.transition = 'opacity 0.4s ease, transform 0.4s ease';
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-10px)';
            setTimeout(function () {
                alert.remove();
            }, 400);
        }, 5000);
    });

    // 2. Client-side Table Search Filter
    const searchInputs = document.querySelectorAll('.table-search-input');
    searchInputs.forEach(function (input) {
        input.addEventListener('keyup', function () {
            const query = this.value.toLowerCase();
            const targetTableId = this.getAttribute('data-table');
            const table = document.getElementById(targetTableId);
            if (!table) return;

            const rows = table.querySelectorAll('tbody tr');
            rows.forEach(function (row) {
                const text = row.textContent.toLowerCase();
                if (text.includes(query)) {
                    row.style.display = '';
                } else {
                    row.style.display = 'none';
                }
            });
        });
    });

    // 3. Print Payslip Trigger
    const printBtn = document.getElementById('btnPrintPayslip');
    if (printBtn) {
        printBtn.addEventListener('click', function () {
            window.print();
        });
    }

    // 4. Dynamic Live Totals in Allowance/Deduction Config
    // Percentage items are turned into rupees for a full month with no unpaid leave
    // or overtime: % of basic uses the base salary, % of gross uses basic + allowances.
    function rupees(value) {
        return '₹' + value.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
    }

    function updateConfigTotals() {
        const form = document.getElementById('payConfigForm');
        if (!form) return;
        const basic = parseFloat(form.dataset.base) || 0;

        function amountOf(inp, gross) {
            const value = parseFloat(inp.value) || 0;
            const percentOf = inp.dataset.percentOf;
            if (!percentOf) return value;  // fixed rupee amount
            const amount = (percentOf === 'GROSS' ? gross : basic) * value / 100;
            const preview = inp.closest('.form-group').querySelector('.pct-preview');
            if (preview) preview.textContent = '= ' + rupees(amount) + ' a month (full month)';
            return amount;
        }

        let totalAllowances = 0;
        document.querySelectorAll('.allowance-input').forEach(function (inp) {
            totalAllowances += amountOf(inp, 0);
        });

        const gross = basic + totalAllowances;
        let totalDeductions = 0;
        document.querySelectorAll('.deduction-input').forEach(function (inp) {
            totalDeductions += amountOf(inp, gross);
        });

        document.getElementById('lblTotalAllowances').textContent = rupees(totalAllowances);
        document.getElementById('lblTotalDeductions').textContent = rupees(totalDeductions);
    }

    document.querySelectorAll('.allowance-input, .deduction-input').forEach(function (input) {
        input.addEventListener('input', updateConfigTotals);
    });
});
