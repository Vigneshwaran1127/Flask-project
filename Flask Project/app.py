from flask import Flask, render_template, request, redirect, url_for, flash
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func
import os
from datetime import datetime

app = Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SECRET_KEY'] = 'dev-secret-key'  # change for production
db = SQLAlchemy(app)

# Models
class Product(db.Model):
    product_id = db.Column(db.String, primary_key=True)
    name = db.Column(db.String, nullable=False)

    def __repr__(self):
        return f"<Product {self.product_id} {self.name}>"

class Location(db.Model):
    location_id = db.Column(db.String, primary_key=True)
    name = db.Column(db.String, nullable=False)

    def __repr__(self):
        return f"<Location {self.location_id} {self.name}>"

class ProductMovement(db.Model):
    movement_id = db.Column(db.String, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    from_location = db.Column(db.String, db.ForeignKey('location.location_id'), nullable=True)
    to_location = db.Column(db.String, db.ForeignKey('location.location_id'), nullable=True)
    product_id = db.Column(db.String, db.ForeignKey('product.product_id'), nullable=False)
    qty = db.Column(db.Integer, nullable=False)

    def __repr__(self):
        return f"<Movement {self.movement_id} {self.product_id} {self.qty}>"

# Home
@app.route('/')
def index():
    return render_template('base.html')

# --- Product CRUD ---
@app.route('/products')
def products():
    items = Product.query.order_by(Product.product_id).all()
    return render_template('products.html', products=items)

@app.route('/products/add', methods=['GET', 'POST'])
def add_product():
    if request.method == 'POST':
        pid = request.form['product_id'].strip()
        name = request.form['name'].strip()
        if not pid or not name:
            flash('Product ID and name required', 'danger')
        else:
            if Product.query.get(pid):
                flash('Product ID already exists', 'danger')
            else:
                db.session.add(Product(product_id=pid, name=name))
                db.session.commit()
                flash('Product added', 'success')
                return redirect(url_for('products'))
    return render_template('product_form.html', action='Add', product=None)

@app.route('/products/edit/<pid>', methods=['GET', 'POST'])
def edit_product(pid):
    product = Product.query.get_or_404(pid)
    if request.method == 'POST':
        name = request.form['name'].strip()
        if not name:
            flash('Name required', 'danger')
        else:
            product.name = name
            db.session.commit()
            flash('Product updated', 'success')
            return redirect(url_for('products'))
    return render_template('product_form.html', action='Edit', product=product)

@app.route('/products/delete/<pid>', methods=['POST'])
def delete_product(pid):
    product = Product.query.get_or_404(pid)
    # Optional: check for existing movements
    db.session.delete(product)
    db.session.commit()
    flash('Product deleted', 'success')
    return redirect(url_for('products'))

# --- Location CRUD ---
@app.route('/locations')
def locations():
    items = Location.query.order_by(Location.location_id).all()
    return render_template('locations.html', locations=items)

@app.route('/locations/add', methods=['GET', 'POST'])
def add_location():
    if request.method == 'POST':
        lid = request.form['location_id'].strip()
        name = request.form['name'].strip()
        if not lid or not name:
            flash('Location ID and name required', 'danger')
        else:
            if Location.query.get(lid):
                flash('Location ID already exists', 'danger')
            else:
                db.session.add(Location(location_id=lid, name=name))
                db.session.commit()
                flash('Location added', 'success')
                return redirect(url_for('locations'))
    return render_template('location_form.html', action='Add', location=None)

@app.route('/locations/edit/<lid>', methods=['GET', 'POST'])
def edit_location(lid):
    location = Location.query.get_or_404(lid)
    if request.method == 'POST':
        name = request.form['name'].strip()
        if not name:
            flash('Name required', 'danger')
        else:
            location.name = name
            db.session.commit()
            flash('Location updated', 'success')
            return redirect(url_for('locations'))
    return render_template('location_form.html', action='Edit', location=location)

@app.route('/locations/delete/<lid>', methods=['POST'])
def delete_location(lid):
    location = Location.query.get_or_404(lid)
    db.session.delete(location)
    db.session.commit()
    flash('Location deleted', 'success')
    return redirect(url_for('locations'))

# --- ProductMovement CRUD ---
@app.route('/movements')
def movements():
    items = ProductMovement.query.order_by(ProductMovement.timestamp.desc()).all()
    products = Product.query.order_by(Product.name).all()
    locations = Location.query.order_by(Location.name).all()
    return render_template('movements.html', movements=items, products=products, locations=locations)

@app.route('/movements/add', methods=['GET', 'POST'])
def add_movement():
    products = Product.query.order_by(Product.name).all()
    locations = Location.query.order_by(Location.name).all()
    if request.method == 'POST':
        mid = request.form['movement_id'].strip()
        ts_raw = request.form.get('timestamp', '').strip()
        from_loc = request.form.get('from_location') or None
        to_loc = request.form.get('to_location') or None
        product_id = request.form.get('product_id')
        qty = request.form.get('qty')
        if not mid or not product_id or not qty:
            flash('Movement ID, product and qty required', 'danger')
        else:
            try:
                qty = int(qty)
            except ValueError:
                flash('Quantity must be an integer', 'danger')
                return render_template('movement_form.html', action='Add', movement=None, products=products, locations=locations)
            if qty <= 0:
                flash('Quantity must be > 0', 'danger')
            else:
                if ProductMovement.query.get(mid):
                    flash('Movement ID already exists', 'danger')
                else:
                    ts = None
                    if ts_raw:
                        try:
                            ts = datetime.fromisoformat(ts_raw)
                        except Exception:
                            ts = datetime.utcnow()
                    else:
                        ts = datetime.utcnow()
                    mov = ProductMovement(
                        movement_id=mid,
                        timestamp=ts,
                        from_location=from_loc if from_loc else None,
                        to_location=to_loc if to_loc else None,
                        product_id=product_id,
                        qty=qty
                    )
                    db.session.add(mov)
                    db.session.commit()
                    flash('Movement recorded', 'success')
                    return redirect(url_for('movements'))
    return render_template('movement_form.html', action='Add', movement=None, products=products, locations=locations)

@app.route('/movements/delete/<mid>', methods=['POST'])
def delete_movement(mid):
    mov = ProductMovement.query.get_or_404(mid)
    db.session.delete(mov)
    db.session.commit()
    flash('Movement deleted', 'success')
    return redirect(url_for('movements'))

# --- Report: balance qty per product per location ---
@app.route('/report')
def report():
    # Build list of all product-location combinations that have non-zero balance
    # Approach: For each product and location, sum qty where to_location==loc (add)
    # minus sum qty where from_location==loc (subtract)
    # Use SQL aggregation for efficiency.
    # First get all products and locations
    products = Product.query.order_by(Product.product_id).all()
    locations = Location.query.order_by(Location.location_id).all()

    balances = []

    for p in products:
        for loc in locations:
            # sum of incoming
            inc = db.session.query(func.coalesce(func.sum(ProductMovement.qty), 0)).filter(
                ProductMovement.product_id == p.product_id,
                ProductMovement.to_location == loc.location_id
            ).scalar()
            out = db.session.query(func.coalesce(func.sum(ProductMovement.qty), 0)).filter(
                ProductMovement.product_id == p.product_id,
                ProductMovement.from_location == loc.location_id
            ).scalar()
            bal = (inc or 0) - (out or 0)
            # Only include rows where balance != 0 or you can show zeros too (current includes zeros as well)
            if bal != 0:
                balances.append({'product': p, 'location': loc, 'qty': bal})

    # Optionally sort by product then location
    balances.sort(key=lambda x: (x['product'].product_id, x['location'].location_id))
    return render_template('report.html', balances=balances)

# --- Utility: initialize DB & seed data if empty ---
def seed_data():
    # Create tables
    db.create_all()

    # If products empty, seed example products and locations and movements
    if Product.query.count() == 0 and Location.query.count() == 0 and ProductMovement.query.count() == 0:
        # Create 4 products
        products = [
            Product(product_id='P001', name='Product A'),
            Product(product_id='P002', name='Product B'),
            Product(product_id='P003', name='Product C'),
            Product(product_id='P004', name='Product D'),
        ]
        for p in products:
            db.session.add(p)

        # Create 4 locations
        locations = [
            Location(location_id='L001', name='Warehouse X'),
            Location(location_id='L002', name='Warehouse Y'),
            Location(location_id='L003', name='Shop Floor'),
            Location(location_id='L004', name='Returns'),
        ]
        for l in locations:
            db.session.add(l)

        db.session.commit()

        # Create deterministic 20 movements (mix of incoming/outgoing/transfers)
        movements = [
            # inbound to L001
            ('M001','P001', None, 'L001', 50),
            ('M002','P002', None, 'L001', 40),
            ('M003','P003', None, 'L002', 30),
            ('M004','P004', None, 'L003', 20),
            # move A to X (already M001 did incoming), move B to X
            ('M005','P001','L001','L002',10),
            ('M006','P002','L001','L003',15),
            # move A from X to Y
            ('M007','P001','L002','L003',5),
            # more inbound
            ('M008','P001', None, 'L001', 20),
            ('M009','P002', None, 'L004', 5),
            ('M010','P003','L002','L001',10),
            # outbound (to nowhere) e.g. sold
            ('M011','P004','L003', None, 2),
            ('M012','P001','L001', None, 3),
            ('M013','P002','L003','L001',4),
            ('M014','P003', None, 'L003', 8),
            ('M015','P004', None, 'L001', 12),
            ('M016','P001','L001','L003',7),
            ('M017','P002','L001','L002',6),
            ('M018','P004','L001','L003',5),
            ('M019','P003','L003','L004',1),
            ('M020','P001','L003','L004',2),
        ]

        for mid, pid, f, t, q in movements:
            mv = ProductMovement(
                movement_id=mid,
                timestamp=datetime.utcnow(),
                from_location=f,
                to_location=t,
                product_id=pid,
                qty=q
            )
            db.session.add(mv)
        db.session.commit()
        print("Seeded DB with sample products, locations and 20 movements.")

if __name__ == '__main__':
    with app.app_context():
        if not os.path.exists('inventory.db'):
            seed_data()
        else:
            db.create_all()
    app.run(debug=True)
