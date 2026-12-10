SELECT COUNT(*) AS n, COUNTIF(subcategory IS NULL) AS null_subcategory,
COUNTIF(supplier_id IS NULL) AS null_supplier, COUNTIF(animal_type IS NULL) AS null_animal,
COUNTIF(image_ref.version IS NULL) AS null_image_version,
COUNTIF(description_embedding IS NULL) AS null_description_embedding,
COUNTIF(image_embedding IS NULL) AS null_image_embedding FROM cmpe138_project.products;
