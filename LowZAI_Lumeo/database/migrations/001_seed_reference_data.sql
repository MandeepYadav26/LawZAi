-- Seed Reference Data: Jurisdictions, Module A Traffic Categories, Module B 20 Legal Categories

USE lowzai_db;

-- Central & Key State Jurisdictions
INSERT IGNORE INTO jurisdictions (code, name, level) VALUES
('IN', 'India (Central)', 'central'),
('DL', 'Delhi', 'union_territory'),
('MH', 'Maharashtra', 'state'),
('KA', 'Karnataka', 'state'),
('TN', 'Tamil Nadu', 'state'),
('UP', 'Uttar Pradesh', 'state'),
('GJ', 'Gujarat', 'state'),
('RJ', 'Rajasthan', 'state'),
('WB', 'West Bengal', 'state'),
('TS', 'Telangana', 'state'),
('AP', 'Andhra Pradesh', 'state'),
('KL', 'Kerala', 'state'),
('HR', 'Haryana', 'state'),
('PB', 'Punjab', 'state');

-- Module A: 14 Comprehensive Traffic Law Categories
INSERT IGNORE INTO categories (module, slug, name, description, display_order) VALUES
('traffic_law', 'helmet-safety', 'Helmet & Safety', 'Helmet violations, pillion safety, child safety', 1),
('traffic_law', 'glass-visibility', 'Glass & Visibility', 'Black film, tinted glass, curtains, windshield modifications', 2),
('traffic_law', 'number-plates', 'Number Plates', 'Fancy plates, missing plates, incorrect fonts, HSRP', 3),
('traffic_law', 'vehicle-modifications', 'Vehicle Modifications', 'Modified exhaust, horns, headlights, suspension, tyres', 4),
('traffic_law', 'driving-violations', 'Driving Violations', 'Wrong-side driving, rash driving, overspeeding, drunk driving', 5),
('traffic_law', 'parking', 'Parking', 'Wrong parking, no-parking zones, footpath parking', 6),
('traffic_law', 'traffic-signals', 'Traffic Signals', 'Red light jumping, illegal U-turns, wrong lanes', 7),
('traffic_law', 'vehicle-documents', 'Vehicle Documents', 'RC, DL, insurance, PUC, permits', 8),
('traffic_law', 'pollution', 'Pollution', 'Excessive smoke, noise, emission violations', 9),
('traffic_law', 'motorcycle-rules', 'Motorcycle Rules', 'Triple riding, illegal modifications, dangerous riding', 10),
('traffic_law', 'car-rules', 'Car Rules', 'Seat belts, tinted windows, illegal lighting', 11),
('traffic_law', 'commercial-vehicles', 'Commercial Vehicles', 'Overloading, permits, fitness certificates', 12),
('traffic_law', 'road-safety', 'Road Safety', 'Dangerous overtaking, racing, mobile phone usage', 13),
('traffic_law', 'other-violations', 'Other Violations', 'Accident-related duties, traffic obstruction, temporary restrictions', 14);

-- Module B: 20 Indian Legal Categories
INSERT IGNORE INTO categories (module, slug, name, description, display_order) VALUES
('indian_law', 'criminal_laws', 'Criminal Laws', 'BNS 2023, criminal offences, punishments, and exceptions', 1),
('indian_law', 'womens_rights', 'Women''s Rights', 'Domestic violence protection, dowry prohibition, workplace & safety rights', 2),
('indian_law', 'mens_rights', 'Men''s Rights', 'Legal remedies, misuse safeguards, maintenance, and family protection', 3),
('indian_law', 'childrens_rights', 'Children''s Rights', 'Child protection, POCSO, juvenile justice, and right to education', 4),
('indian_law', 'consumer_laws', 'Consumer Protection Laws', 'Consumer Protection Act 2019, e-commerce, defective goods/services', 5),
('indian_law', 'property_laws', 'Property & Land Laws', 'Succession, transfer of property, registration, tenant & land rights', 6),
('indian_law', 'cyber_laws', 'Cybercrime & IT Laws', 'IT Act 2000, identity theft, online fraud, privacy violations', 7),
('indian_law', 'constitutional_laws', 'Constitutional Rights', 'Fundamental rights, equality, liberty, arrest safeguards, writ remedies', 8),
('indian_law', 'employment_laws', 'Employment & Labour Laws', 'Wages, workplace rights, social security, industrial disputes', 9),
('indian_law', 'banking_laws', 'Banking & Financial Laws', 'RBI ombudsman, cheque bounce, loan & digital payment rules', 10),
('indian_law', 'family_laws', 'Marriage & Divorce Laws', 'Hindu Marriage Act, Special Marriage Act, maintenance, custody', 11),
('indian_law', 'education_laws', 'Education Laws', 'RTE Act, university regulations, anti-ragging rules', 12),
('indian_law', 'intellectual_property', 'Intellectual Property Laws', 'Copyright Act, trademarks, patents, infringement remedies', 13),
('indian_law', 'corporate_laws', 'Business & Corporate Laws', 'Companies Act 2013, LLP, contracts, MSME regulations', 14),
('indian_law', 'taxation_laws', 'Taxation Laws', 'Income Tax, GST compliance, filing duties and penalties', 15),
('indian_law', 'environmental_laws', 'Environmental Laws', 'Environment Protection Act 1986, pollution boards, NGT remedies', 16),
('indian_law', 'medical_laws', 'Medical & Healthcare Laws', 'Patient rights, clinical establishments, medical negligence', 17),
('indian_law', 'agricultural_laws', 'Agricultural Laws', 'Farmer protections, essential commodities, APMC/land norms', 18),
('indian_law', 'legal_procedures', 'Police & Legal Procedures', 'BNSS 2023, Zero FIR, e-FIR, bail, arrest rights, evidence (BSA 2023)', 19),
('indian_law', 'government_services', 'Government & Public Services', 'RTI Act 2005, citizen charters, public grievance redressal', 20);
