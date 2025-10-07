from flask import Flask, request, redirect, url_for, Response
from markupsafe import escape # Fix: 'escape' is now imported from markupsafe

# --- App Setup ---
app = Flask(__name__)
app.config['SECRET_KEY'] = 'your_super_secret_key_here' # Needed for security/sessions

# --- In-Memory Data Store ---
# This data will reset every time the server restarts
customers = {
    1: {"name": "Acme Corp", "email": "sales@acme.com", "phone": "555-1234", "status": "Active"},
    2: {"name": "Beta Innovations", "email": "contact@beta.net", "phone": "555-5678", "status": "Prospect"},
    3: {"name": "Gamma Solutions", "email": "help@gamma.io", "phone": "555-9012", "status": "On Hold"},
}
next_id = 4 # Counter for new customer IDs

# --- HTML Templates (Embedded for Single-File Execution) ---

def base_html(title, body_content):
    """Generates the base HTML structure with Tailwind CSS for styling."""
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{title} | Simple CRM</title>
        <script src="https://cdn.tailwindcss.com"></script>
        <style>
            body {{ font-family: 'Inter', sans-serif; }}
        </style>
    </head>
    <body class="bg-gray-50 p-4 sm:p-8">
        <div class="max-w-4xl mx-auto bg-white shadow-xl rounded-xl p-6 sm:p-10">
            <header class="mb-8 border-b pb-4">
                <h1 class="text-4xl font-extrabold text-indigo-700 tracking-tight">{title}</h1>
                <nav class="mt-4 flex space-x-4">
                    <a href="{url_for('customer_list')}" class="text-indigo-600 hover:text-indigo-800 font-medium">Dashboard</a>
                    <a href="{url_for('add_customer')}" class="text-green-600 hover:text-green-800 font-medium">Add New Customer</a>
                </nav>
            </header>
            <main>
                {body_content}
            </main>
        </div>
    </body>
    </html>
    """

def customer_list_html():
    """Generates the HTML for the customer list (Dashboard)."""
    rows = ""
    for cid, data in customers.items():
        status_class = {
            "Active": "bg-green-100 text-green-800",
            "Prospect": "bg-yellow-100 text-yellow-800",
            "On Hold": "bg-red-100 text-red-800"
        }.get(data['status'], "bg-gray-100 text-gray-800")

        rows += f"""
        <tr class="hover:bg-indigo-50 transition duration-150">
            <td class="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
                <a href="{url_for('view_customer', customer_id=cid)}" class="text-indigo-600 hover:text-indigo-900 font-semibold">
                    {escape(data['name'])}
                </a>
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-sm text-gray-500">{escape(data['email'])}</td>
            <td class="px-6 py-4 whitespace-nowrap">
                <span class="px-3 py-1 inline-flex text-xs leading-5 font-semibold rounded-full {status_class}">
                    {escape(data['status'])}
                </span>
            </td>
            <td class="px-6 py-4 whitespace-nowrap text-sm font-medium">
                <a href="{url_for('edit_customer', customer_id=cid)}" class="text-indigo-500 hover:text-indigo-700 mr-4">Edit</a>
                <form action="{url_for('delete_customer', customer_id=cid)}" method="post" class="inline-block" onsubmit="return confirm('Are you sure you want to delete {escape(data['name'])}?');">
                    <button type="submit" class="text-red-500 hover:text-red-700">Delete</button>
                </form>
            </td>
        </tr>
        """

    content = f"""
    <div class="shadow overflow-hidden border-b border-gray-200 sm:rounded-lg">
        <table class="min-w-full divide-y divide-gray-200">
            <thead class="bg-gray-50">
                <tr>
                    <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Name</th>
                    <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Email</th>
                    <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Status</th>
                    <th scope="col" class="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Actions</th>
                </tr>
            </thead>
            <tbody class="bg-white divide-y divide-gray-200">
                {rows if rows else '<tr><td colspan="4" class="px-6 py-4 text-center text-gray-500">No customers found.</td></tr>'}
            </tbody>
        </table>
    </div>
    """
    return base_html("Customer Dashboard", content)

def customer_form_html(customer=None, action_url='/add', title='Add New Customer'):
    """Generates the HTML for the Add/Edit customer form."""
    is_edit = customer is not None
    data = customer if is_edit else {'name': '', 'email': '', 'phone': '', 'status': 'Prospect'}

    status_options = ["Active", "Prospect", "On Hold"]
    status_select = "".join([
        f'<option value="{s}" {"selected" if s == data["status"] else ""}>{s}</option>'
        for s in status_options
    ])

    content = f"""
    <form method="POST" action="{action_url}" class="space-y-6">
        <div>
            <label for="name" class="block text-sm font-medium text-gray-700">Customer Name</label>
            <input type="text" id="name" name="name" value="{escape(data['name'])}" required
                   class="mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-3 focus:ring-indigo-500 focus:border-indigo-500">
        </div>

        <div>
            <label for="email" class="block text-sm font-medium text-gray-700">Email Address</label>
            <input type="email" id="email" name="email" value="{escape(data['email'])}" required
                   class="mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-3 focus:ring-indigo-500 focus:border-indigo-500">
        </div>

        <div>
            <label for="phone" class="block text-sm font-medium text-gray-700">Phone Number</label>
            <input type="tel" id="phone" name="phone" value="{escape(data['phone'])}"
                   class="mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-3 focus:ring-indigo-500 focus:border-indigo-500">
        </div>

        <div>
            <label for="status" class="block text-sm font-medium text-gray-700">Status</label>
            <select id="status" name="status" required
                    class="mt-1 block w-full border border-gray-300 rounded-md shadow-sm p-3 focus:ring-indigo-500 focus:border-indigo-500">
                {status_select}
            </select>
        </div>

        <button type="submit" class="w-full flex justify-center py-3 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-indigo-500 transition duration-150">
            { 'Update Customer' if is_edit else 'Add Customer' }
        </button>
    </form>
    """
    return base_html(title, content)

def customer_view_html(customer_id, customer):
    """Generates the HTML for viewing a single customer."""
    content = f"""
    <div class="border rounded-lg p-6 bg-white shadow-md space-y-4">
        <p class="text-sm font-medium text-gray-500">ID: <span class="text-gray-900 font-semibold">{customer_id}</span></p>

        <div class="flex items-center space-x-4">
            <h2 class="text-3xl font-bold text-gray-900">{escape(customer['name'])}</h2>
            <span class="px-3 py-1 inline-flex text-sm leading-5 font-semibold rounded-full bg-indigo-100 text-indigo-800">
                {escape(customer['status'])}
            </span>
        </div>

        <div class="space-y-3 pt-4 border-t mt-4">
            <div class="flex items-center">
                <svg class="w-5 h-5 text-indigo-500 mr-3" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8m-17 4v7a2 2 0 002 2h12a2 2 0 002-2v-7"></path></svg>
                <p class="text-gray-600 font-medium">Email: <a href="mailto:{escape(customer['email'])}" class="text-indigo-600 hover:underline">{escape(customer['email'])}</a></p>
            </div>
            <div class="flex items-center">
                <svg class="w-5 h-5 text-indigo-500 mr-3" fill="none" stroke="currentColor" viewBox="0 0 24 24" xmlns="http://www.w3.org/2000/svg"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M3 5a2 2 0 012-2h14a2 2 0 012 2v10a2 2 0 01-2 2h-14a2 2 0 01-2-2V5zm19 0l-9 6-9-6"></path></svg>
                <p class="text-gray-600 font-medium">Phone: <span class="text-gray-900">{escape(customer['phone'])}</span></p>
            </div>
        </div>

        <div class="mt-6 pt-6 border-t flex space-x-4">
            <a href="{url_for('edit_customer', customer_id=customer_id)}" class="py-2 px-4 border border-transparent rounded-md shadow-sm text-sm font-medium text-white bg-indigo-600 hover:bg-indigo-700 transition duration-150">Edit Customer</a>
            <a href="{url_for('customer_list')}" class="py-2 px-4 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 transition duration-150">Back to Dashboard</a>
        </div>
    </div>
    """
    return base_html(f"View Customer: {customer['name']}", content)

def error_page(message, status_code=404):
    """Generates a simple error page."""
    content = f"""
    <div class="text-center py-12">
        <h2 class="text-5xl font-extrabold text-red-600 mb-4">{status_code} Error</h2>
        <p class="text-xl text-gray-700 mb-8">{escape(message)}</p>
        <a href="{url_for('customer_list')}" class="text-indigo-600 hover:text-indigo-800 font-medium border-b border-indigo-600">Go to Dashboard</a>
    </div>
    """
    return Response(base_html("Error", content), status=status_code)

# --- Routes and Logic ---

@app.route('/')
def customer_list():
    """Displays the main dashboard with the list of all customers."""
    return customer_list_html()

@app.route('/add', methods=['GET', 'POST'])
def add_customer():
    """Handles adding a new customer."""
    global next_id
    if request.method == 'POST':
        name = request.form.get('name')
        email = request.form.get('email')
        phone = request.form.get('phone')
        status = request.form.get('status')

        if not name or not email:
            return error_page("Name and Email are required fields.", 400)

        # Add the new customer
        customers[next_id] = {'name': name, 'email': email, 'phone': phone, 'status': status}
        next_id += 1
        
        # Redirect back to the dashboard
        return redirect(url_for('customer_list'))

    # GET request: show the add form
    return customer_form_html(title="Add New Customer")

@app.route('/view/<int:customer_id>')
def view_customer(customer_id):
    """Displays details for a single customer."""
    customer = customers.get(customer_id)
    if customer is None:
        return error_page(f"Customer with ID {customer_id} not found.")

    return customer_view_html(customer_id, customer)

@app.route('/edit/<int:customer_id>', methods=['GET', 'POST'])
def edit_customer(customer_id):
    """Handles editing an existing customer."""
    customer = customers.get(customer_id)
    if customer is None:
        return error_page(f"Customer with ID {customer_id} not found.")

    if request.method == 'POST':
        customer['name'] = request.form.get('name')
        customer['email'] = request.form.get('email')
        customer['phone'] = request.form.get('phone')
        customer['status'] = request.form.get('status')
        
        if not customer['name'] or not customer['email']:
            return error_page("Name and Email are required fields.", 400)

        # Redirect back to the customer's view page
        return redirect(url_for('view_customer', customer_id=customer_id))

    # GET request: show the edit form
    return customer_form_html(customer=customer, action_url=url_for('edit_customer', customer_id=customer_id), title=f"Edit: {customer['name']}")

@app.route('/delete/<int:customer_id>', methods=['POST'])
def delete_customer(customer_id):
    """Handles deleting a customer."""
    if customer_id in customers:
        del customers[customer_id]
        return redirect(url_for('customer_list'))
    else:
        return error_page(f"Customer with ID {customer_id} not found.")


# --- App Run Block ---

if __name__ == '__main__':
    # You would typically run this with 'flask run' in a real deployment
    # Using app.run() here for easy execution in a single-file environment
    print("Running Flask app. Open in your browser: http://127.0.0.1:5000/")
    app.run(debug=True)
