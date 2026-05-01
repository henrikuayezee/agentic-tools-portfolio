"""
Tool: Freelancers Paymenrt
Category: Project Management and HR
Description: A component of the Freelancers Paymenrt tool.
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import csv
from decimal import Decimal
from collections import defaultdict
import os

class PaymentSummarizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Payment Summarizer Tool")
        self.root.geometry("900x700")
        self.root.resizable(True, True)

        # Store uploaded files
        self.input_files = []

        # Create main frame
        main_frame = ttk.Frame(root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

        # Configure grid weights
        root.columnconfigure(0, weight=1)
        root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(0, weight=1)
        main_frame.rowconfigure(4, weight=1)

        # Title
        title_label = ttk.Label(main_frame, text="Payment Summarizer",
                               font=('Helvetica', 16, 'bold'))
        title_label.grid(row=0, column=0, pady=10, sticky=tk.W)

        # File upload section
        self.create_file_section(main_frame)

        # Column mapping section
        self.create_column_section(main_frame)

        # Action buttons
        self.create_action_section(main_frame)

        # Output/Log section
        self.create_output_section(main_frame)

    def create_file_section(self, parent):
        """Create file upload section"""
        file_frame = ttk.LabelFrame(parent, text="1. Upload Input Files", padding="10")
        file_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=5)
        file_frame.columnconfigure(0, weight=1)

        # Files listbox
        files_container = ttk.Frame(file_frame)
        files_container.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=5)
        files_container.columnconfigure(0, weight=1)

        self.files_listbox = tk.Listbox(files_container, height=4, selectmode=tk.SINGLE)
        self.files_listbox.grid(row=0, column=0, sticky=(tk.W, tk.E))

        scrollbar = ttk.Scrollbar(files_container, orient=tk.VERTICAL,
                                 command=self.files_listbox.yview)
        scrollbar.grid(row=0, column=1, sticky=(tk.N, tk.S))
        self.files_listbox.config(yscrollcommand=scrollbar.set)

        # Buttons
        btn_frame = ttk.Frame(file_frame)
        btn_frame.grid(row=1, column=0, pady=5, sticky=tk.W)

        ttk.Button(btn_frame, text="Add Files",
                  command=self.add_files).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Remove Selected",
                  command=self.remove_file).pack(side=tk.LEFT, padx=5)
        ttk.Button(btn_frame, text="Clear All",
                  command=self.clear_files).pack(side=tk.LEFT, padx=5)

    def create_column_section(self, parent):
        """Create column mapping section"""
        col_frame = ttk.LabelFrame(parent, text="2. Configure Column Names",
                                  padding="10")
        col_frame.grid(row=2, column=0, sticky=(tk.W, tk.E), pady=5)
        col_frame.columnconfigure(1, weight=1)

        # Required columns
        ttk.Label(col_frame, text="Required Columns:",
                 font=('Helvetica', 9, 'bold')).grid(row=0, column=0,
                                                     columnspan=2, sticky=tk.W, pady=5)

        ttk.Label(col_frame, text="Email Column:").grid(row=1, column=0,
                                                        sticky=tk.W, padx=5, pady=2)
        self.email_col_var = tk.StringVar(value="Personal Email")
        ttk.Entry(col_frame, textvariable=self.email_col_var).grid(row=1, column=1,
                                                                    sticky=(tk.W, tk.E),
                                                                    padx=5, pady=2)

        ttk.Label(col_frame, text="Amount Column:").grid(row=2, column=0,
                                                         sticky=tk.W, padx=5, pady=2)
        self.amount_col_var = tk.StringVar(value="Amount payable")
        ttk.Entry(col_frame, textvariable=self.amount_col_var).grid(row=2, column=1,
                                                                     sticky=(tk.W, tk.E),
                                                                     padx=5, pady=2)

        # Optional columns
        ttk.Label(col_frame, text="Optional Columns:",
                 font=('Helvetica', 9, 'bold')).grid(row=3, column=0,
                                                     columnspan=2, sticky=tk.W, pady=(10, 5))

        ttk.Label(col_frame, text="Name Column:").grid(row=4, column=0,
                                                       sticky=tk.W, padx=5, pady=2)
        self.name_col_var = tk.StringVar(value="Name ")
        ttk.Entry(col_frame, textvariable=self.name_col_var).grid(row=4, column=1,
                                                                   sticky=(tk.W, tk.E),
                                                                   padx=5, pady=2)

        ttk.Label(col_frame, text="Country Column:").grid(row=5, column=0,
                                                          sticky=tk.W, padx=5, pady=2)
        self.country_col_var = tk.StringVar(value="Country")
        ttk.Entry(col_frame, textvariable=self.country_col_var).grid(row=5, column=1,
                                                                      sticky=(tk.W, tk.E),
                                                                      padx=5, pady=2)

        ttk.Label(col_frame, text="Tier Column:").grid(row=6, column=0,
                                                       sticky=tk.W, padx=5, pady=2)
        self.tier_col_var = tk.StringVar(value="Tier")
        ttk.Entry(col_frame, textvariable=self.tier_col_var).grid(row=6, column=1,
                                                                   sticky=(tk.W, tk.E),
                                                                   padx=5, pady=2)

        ttk.Label(col_frame, text="Month Column:").grid(row=7, column=0,
                                                        sticky=tk.W, padx=5, pady=2)
        self.month_col_var = tk.StringVar(value="Month")
        ttk.Entry(col_frame, textvariable=self.month_col_var).grid(row=7, column=1,
                                                                    sticky=(tk.W, tk.E),
                                                                    padx=5, pady=2)

    def create_action_section(self, parent):
        """Create action buttons section"""
        action_frame = ttk.Frame(parent)
        action_frame.grid(row=3, column=0, pady=10, sticky=tk.W)

        self.generate_btn = ttk.Button(action_frame, text="3. Generate Summary",
                                       command=self.generate_summary,
                                       style='Accent.TButton')
        self.generate_btn.pack(side=tk.LEFT, padx=5)

        ttk.Button(action_frame, text="Clear Log",
                  command=self.clear_log).pack(side=tk.LEFT, padx=5)

    def create_output_section(self, parent):
        """Create output/log section"""
        output_frame = ttk.LabelFrame(parent, text="Output Log", padding="10")
        output_frame.grid(row=4, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), pady=5)
        output_frame.columnconfigure(0, weight=1)
        output_frame.rowconfigure(0, weight=1)

        self.output_text = scrolledtext.ScrolledText(output_frame, wrap=tk.WORD,
                                                     height=15, font=('Consolas', 9))
        self.output_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))

    def add_files(self):
        """Add files to the list"""
        files = filedialog.askopenfilenames(
            title="Select CSV Files",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")]
        )

        for file in files:
            if file not in self.input_files:
                self.input_files.append(file)
                self.files_listbox.insert(tk.END, os.path.basename(file))
                self.log(f"Added: {os.path.basename(file)}")

    def remove_file(self):
        """Remove selected file"""
        selection = self.files_listbox.curselection()
        if selection:
            index = selection[0]
            filename = os.path.basename(self.input_files[index])
            del self.input_files[index]
            self.files_listbox.delete(index)
            self.log(f"Removed: {filename}")

    def clear_files(self):
        """Clear all files"""
        self.input_files.clear()
        self.files_listbox.delete(0, tk.END)
        self.log("Cleared all files")

    def clear_log(self):
        """Clear output log"""
        self.output_text.delete(1.0, tk.END)

    def log(self, message):
        """Add message to output log"""
        self.output_text.insert(tk.END, message + "\n")
        self.output_text.see(tk.END)
        self.root.update_idletasks()

    def parse_amount(self, amount_str):
        """Parse amount string and return (currency, value)"""
        if not amount_str or amount_str.strip() == '':
            return None, Decimal('0')

        amount_str = amount_str.strip()

        if amount_str.startswith('$'):
            value_str = amount_str.replace('$', '').replace(',', '')
            return 'USD', Decimal(value_str)
        elif amount_str.startswith('GHS'):
            value_str = amount_str.replace('GHS', '').replace(',', '')
            return 'GHS', Decimal(value_str)
        else:
            # Try to parse as number (default to USD)
            try:
                value_str = amount_str.replace(',', '')
                return 'USD', Decimal(value_str)
            except:
                return None, Decimal('0')

    def generate_summary(self):
        """Generate summary from input files"""
        if not self.input_files:
            messagebox.showwarning("No Files", "Please add at least one input file!")
            return

        # Get column names
        email_col = self.email_col_var.get().strip()
        amount_col = self.amount_col_var.get().strip()
        name_col = self.name_col_var.get().strip()
        country_col = self.country_col_var.get().strip()
        tier_col = self.tier_col_var.get().strip()
        month_col = self.month_col_var.get().strip()

        if not email_col or not amount_col:
            messagebox.showerror("Missing Columns",
                               "Email and Amount columns are required!")
            return

        self.log("\n" + "="*60)
        self.log("STARTING SUMMARY GENERATION")
        self.log("="*60)

        # Data structure: {email_lower: {name, country, tier, month, usd_total, ghs_total}}
        email_data = defaultdict(lambda: {
            'name': '',
            'country': '',
            'tier': '',
            'month': '',
            'usd_total': Decimal('0'),
            'ghs_total': Decimal('0')
        })

        # Track totals for verification
        total_usd = Decimal('0')
        total_ghs = Decimal('0')

        # Process each input file
        for file_path in self.input_files:
            filename = os.path.basename(file_path)
            self.log(f"\nProcessing: {filename}")

            file_usd = Decimal('0')
            file_ghs = Decimal('0')
            row_count = 0

            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)

                    for row in reader:
                        email = row.get(email_col, '').strip()
                        if not email:
                            continue

                        email_lower = email.lower()
                        amount_str = row.get(amount_col, '').strip()

                        # Parse amount
                        currency, value = self.parse_amount(amount_str)

                        # Update totals
                        if currency == 'USD':
                            email_data[email_lower]['usd_total'] += value
                            file_usd += value
                            total_usd += value
                        elif currency == 'GHS':
                            email_data[email_lower]['ghs_total'] += value
                            file_ghs += value
                            total_ghs += value

                        # Store other info (use first occurrence)
                        if not email_data[email_lower]['name'] and name_col:
                            email_data[email_lower]['name'] = row.get(name_col, '').strip()

                        if not email_data[email_lower]['country'] and country_col:
                            email_data[email_lower]['country'] = row.get(country_col, '').strip()

                        if not email_data[email_lower]['tier'] and tier_col:
                            email_data[email_lower]['tier'] = row.get(tier_col, '').strip()

                        if not email_data[email_lower]['month'] and month_col:
                            email_data[email_lower]['month'] = row.get(month_col, '').strip()

                        row_count += 1

                self.log(f"  ✓ Processed {row_count} rows")
                self.log(f"  USD: ${file_usd:,.2f}")
                self.log(f"  GHS: GHS{file_ghs:,.2f}")

            except Exception as e:
                self.log(f"  ✗ Error: {str(e)}")
                messagebox.showerror("Error", f"Error processing {filename}:\n{str(e)}")
                return

        # Generate summary rows
        self.log(f"\nGenerating summary for {len(email_data)} unique emails...")

        summary_rows = []
        for email_lower, data in sorted(email_data.items()):
            # Format amount payable
            amount_parts = []

            if data['usd_total'] > 0:
                amount_parts.append(f"${data['usd_total']:.2f}")

            if data['ghs_total'] > 0:
                ghs_str = f"{data['ghs_total']:,.2f}"
                amount_parts.append(f"GHS{ghs_str}")

            if len(amount_parts) > 1:
                amount_payable = " + ".join(amount_parts)
            elif len(amount_parts) == 1:
                amount_payable = amount_parts[0]
            else:
                amount_payable = "$0.00"

            row_dict = {'Personal Email': email_lower}

            if name_col:
                row_dict['Name '] = data['name']
            if country_col:
                row_dict['Country'] = data['country']
            if tier_col:
                row_dict['Tier'] = data['tier']
            if month_col:
                row_dict['Month'] = data['month']

            row_dict['Amount Payable'] = amount_payable

            summary_rows.append(row_dict)

        # Save summary
        output_file = filedialog.asksaveasfilename(
            title="Save Summary File",
            defaultextension=".csv",
            filetypes=[("CSV Files", "*.csv"), ("All Files", "*.*")],
            initialfile="Payment_Summary.csv"
        )

        if not output_file:
            self.log("\n✗ Summary generation cancelled")
            return

        try:
            with open(output_file, 'w', encoding='utf-8', newline='') as f:
                # Determine fieldnames
                fieldnames = []
                if name_col:
                    fieldnames.append('Name ')
                fieldnames.append('Personal Email')
                if country_col:
                    fieldnames.append('Country')
                if tier_col:
                    fieldnames.append('Tier')
                if month_col:
                    fieldnames.append('Month')
                fieldnames.append('Amount Payable')

                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(summary_rows)

            self.log(f"\n✓ Summary saved to: {os.path.basename(output_file)}")

            # Display totals
            self.log("\n" + "="*60)
            self.log("SUMMARY TOTALS:")
            self.log("="*60)
            self.log(f"Unique emails: {len(summary_rows)}")
            self.log(f"Total USD: ${total_usd:,.2f}")
            self.log(f"Total GHS: GHS{total_ghs:,.2f}")
            self.log("="*60)

            messagebox.showinfo("Success",
                              f"Summary generated successfully!\n\n"
                              f"Unique emails: {len(summary_rows)}\n"
                              f"Total USD: ${total_usd:,.2f}\n"
                              f"Total GHS: GHS{total_ghs:,.2f}\n\n"
                              f"Saved to: {os.path.basename(output_file)}")

        except Exception as e:
            self.log(f"\n✗ Error saving file: {str(e)}")
            messagebox.showerror("Error", f"Error saving summary:\n{str(e)}")

def main():
    root = tk.Tk()
    app = PaymentSummarizerApp(root)
    root.mainloop()

if __name__ == "__main__":
    main()
