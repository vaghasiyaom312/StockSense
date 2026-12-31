CREATE TABLE products (
  sku TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  category TEXT NOT NULL,
  shelf_life_days INTEGER NOT NULL CHECK (shelf_life_days > 0),
  unit_cost REAL NOT NULL CHECK (unit_cost > 0),
  case_size INTEGER NOT NULL CHECK (case_size > 0)
);

CREATE TABLE demand (
  day TEXT NOT NULL,
  sku TEXT NOT NULL REFERENCES products (sku),
  units INTEGER NOT NULL CHECK (units >= 0),
  PRIMARY KEY (day, sku)
);

CREATE TABLE deliveries (
  batch_id TEXT PRIMARY KEY,
  sku TEXT NOT NULL REFERENCES products (sku),
  received TEXT NOT NULL,
  expiry TEXT NOT NULL,
  units INTEGER NOT NULL CHECK (units > 0),
  CHECK (expiry >= received)
);

-- Filled by the replay: what is on the shelf at the end of the last day.
CREATE TABLE stock (
  batch_id TEXT PRIMARY KEY REFERENCES deliveries (batch_id),
  units INTEGER NOT NULL CHECK (units > 0),
  at_risk INTEGER NOT NULL CHECK (at_risk BETWEEN 0 AND units)
);

-- Filled by the replay: the same demand under both rotation rules.
CREATE TABLE rotation (
  sku TEXT NOT NULL REFERENCES products (sku),
  rule TEXT NOT NULL CHECK (rule IN ('fifo', 'lifo')),
  wasted INTEGER NOT NULL,
  sold INTEGER NOT NULL,
  missed INTEGER NOT NULL,
  PRIMARY KEY (sku, rule)
);
