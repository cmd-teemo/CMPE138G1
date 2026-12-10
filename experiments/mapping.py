"""Apply entity, 1:N and multivalued-attribute mapping to the actual eight entities."""
import json

from app.queries import ROOT

TYPES = {"INTEGER": "INT64", "FLOAT": "FLOAT64", "BOOLEAN": "BOOL"}


def generate():
    schema = json.loads((ROOT / "evidence/phase3-retrospective/schema.json").read_text())
    relations = []
    keys = {"customers": ["customer_id"], "orders": ["order_id"], "order_items": ["order_item_id"],
            "products": ["product_id"], "product_images": ["uri"], "product_manuals": ["uri"],
            "pc_customer_profiles": ["customer_id"], "pc_product_pairs": ["product_id", "related_product_id"]}
    for table in schema:
        name, fields = table["table"], table["fields"]
        key = keys[name]
        parent = {"name": "map_" + name, "source": name, "key": key, "columns": [], "rule": "strong entity / aggregate entity"}
        children = []
        def walk(items, prefix=""):
            for field in items:
                path = prefix + field["name"]
                if field.get("mode") == "REPEATED":
                    child_key = key + ["position"]
                    child_columns = [{"name": k, "type": "STRING" if k == "uri" else "INT64"} for k in key]
                    child_columns += [{"name": "position", "type": "INT64"}]
                    values = field.get("fields", [{"name": "value", "type": field["type"]}])
                    child_columns += [{"name": f["name"], "type": TYPES.get(f["type"], f["type"])} for f in values]
                    children.append({"name": "map_" + name + "_" + path, "source": name + "." + path,
                                     "key": child_key, "columns": child_columns,
                                     "foreign_key": {"columns": key, "references": parent["name"]},
                                     "rule": "multivalued attribute; ordinal preserves duplicates and array order"})
                elif field["type"] == "RECORD":
                    parent["columns"].append({"name": path + "_present", "type": "BOOL"})
                    walk(field["fields"], path + "_")
                else:
                    parent["columns"].append({"name": path, "type": TYPES.get(field["type"], field["type"])})
        walk(fields)
        relations += [parent] + children
    names = {r["name"] for r in relations}
    assert len(names) == len(relations) == 15
    for relation in relations:
        assert set(relation["key"]) <= {c["name"] for c in relation["columns"]}
        if "foreign_key" in relation:
            assert relation["foreign_key"]["references"] in names
    return {"method": ["Strong entity -> relation, entity identifier -> primary key.",
                       "1:N relationship -> foreign key on the N side; retain nullable participation.",
                       "Directed pair -> two role-specific product references and a composite identifier.",
                       "Composite attribute -> scalar components and a presence bit for nullable STRUCT.",
                       "Multivalued attribute -> child relation with parent key and ordinal.",
                       "JSON details remain opaque scalar documents; no internal FD is asserted."],
            "input_entities": len(schema), "output_relations": len(relations), "relations": relations,
            "differences": [
                "customers, orders, order_items and pc_product_pairs keep the same columns and keys.",
                "products flattens three STRUCTs and adds three presence bits; three arrays become child relations.",
                "product_images and product_manuals flatten ref and add a presence bit; each metadata array becomes a child relation.",
                "pc_customer_profiles becomes a customer-key header plus purchased-product and purchased-category children.",
                "Ordinals are an implementation extension to unordered ER multivalued attributes; they preserve the actual arrays exactly.",
                "BigQuery declarations remain unenforced. Orphan product IDs are represented, not silently dropped or declared valid.",
                "No invented store, supplier, manual-product or product-ID/image relationship is introduced; only products.uri links to image.uri.",
                "The mapping is independent of the later Part D generation/version BCNF split; mapping alone does not normalize transitive FDs."
            ]}
