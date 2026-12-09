URBAN INFRASTRUCTURE RESEARCH UNIT

## Road Network Assessment

## 1. Executive Summary

This report reviews road connectivity, surface conditions, and access to essential services in the study area. Field observations were combined with mapped network data.

The assessment identified uneven road widths, a small number of missing links, and drainage constraints near low-lying areas. Recommendations focus on safer junctions and better access.

## 2. Site Photograph

Figure 1. Typical two-lane access road (illustrative)

![Image](file:///P:/Granite%20Docling%20v2/data/output/scanned/sample_scanned_report/images/image_000000_7b3a173d23faf67588d82e241def8b40b8cec2d0297be6ffeb6266964c4543fd.png)

Chart Type: illustration | Title: Typical two-lane access road (illustrative) | Description: An illustration showing a typical two-lane access road in perspective view, with trees or lamp posts on either side. | Visual Elements: road, center line, trees/lamp posts | Confidence: 0.95

Illustration

{'is_chart': False, 'is_diagram': False, 'is_general_image': True, 'chart_type': 'illustration', 'title': 'Typical two-lane access road (illustrative)', 'description': 'An illustration showing a typical two-lane access road in perspective view, with trees or lamp posts on either side.', 'x_axis_label': '', 'y_axis_label': '', 'legends': [], 'categories': [], 'confidence': '0.95', 'extraction_sources': ['rapidocr', 'gemini_vlm'], 'panels': [], 'visual_elements': [{'element': 'road', 'role': 'main subject', 'confidence': 0.95}, {'element': 'center line', 'role': 'road marking', 'confidence': 0.9}, {'element': 'trees/lamp posts', 'role': 'scenery', 'confidence': 0.85}], 'extracted_text': ['Figure 1. Typical two-lane access road (illustrative)'], 'labels_detected': ['Figure 1. Typical two-lane access road (illustrative)']}

URBAN INFRASTRUCTURE RESEARCH UNIT

## Survey Observations

## 3. Road Segment Inventory

The following sample records summarize the field survey.

| Segment ID   | Road Class   |   Width (m) | Condition   |
|--------------|--------------|-------------|-------------|
| RD-001       | Arterial     |        12.0 | Good        |
| RD-002       | Collector    |         8.5 | Fair        |
| RD-003       | Local        |         5.0 | Poor        |
| RD-004       | Collector    |         7.8 | Good        |
| RD-005       | Local        |         4.5 | Fair        |

## Notes

- Width measured curb-to-curb where applicable.
- Condition is a visual field rating, not a structural audit.
- Values are fictional and provided for document-processing tests.

Technical Review Report | Page 2

URBAN INFRASTRUCTURE RESEARCH UNIT

## Connectivity and Performance

## 4. Road Condition Distribution

Figure 2. Count of surveyed segments by condition

![Image](file:///P:/Granite%20Docling%20v2/data/output/scanned/sample_scanned_report/images/image_000001_02926d896684218fcec0e8609df69694dd29b49c1a0b0df8000e8cfc33dc6afe.png)

Chart Type: bar_chart | Title: Count of surveyed segments by condition | Legends: Value | Categories: Good, Fair, Poor, Very poor | Confidence: 0.943

Bar chart

| Category   |   Value |
|------------|---------|
| Good       |       7 |
| Fair       |      11 |
| Poor       |       5 |
| Very poor  |       9 |

{'is_chart': True, 'is_diagram': False, 'is_general_image': False, 'chart_type': 'bar_chart', 'title': 'Count of surveyed segments by condition', 'description': 'Bar chart showing the count of surveyed segments categorized by condition (Good, Fair, Poor, Very poor).', 'x_axis_label': '', 'y_axis_label': '', 'legends': ['Value'], 'categories': ['Good', 'Fair', 'Poor', 'Very poor'], 'confidence': '0.943', 'extraction_sources': ['rapidocr', 'opencv', 'gemini_vlm'], 'panels': [{'chart_type': 'bar_chart', 'title': 'Count of surveyed segments by condition', 'x_axis_label': '', 'y_axis_label': '', 'legends': ['Value'], 'categories': ['Good', 'Fair', 'Poor', 'Very poor'], 'data_series': [{'series_name': 'Value', 'points': [{'point_label': 'Fair', 'point_value': '11.0', 'percentage': '34.4'}, {'point_label': 'Very poor', 'point_value': '9.0', 'percentage': '28.1'}, {'point_label': 'Good', 'point_value': '7.0', 'percentage': '21.9'}, {'point_label': 'Poor', 'point_value': '5.0', 'percentage': '15.6'}]}]}], 'extracted_text': ['11', '9', '7', '5', 'Good', 'Fair', 'Poor', 'Very poor']}

## 5. Simplified Network Sketch

Technical Review Report | Page 3

![Image](file:///P:/Granite%20Docling%20v2/data/output/scanned/sample_scanned_report/images/image_000002_11e6ef6338a11c6602683266952cf9b5620067e3815d57ffcb7e88b72fe5a103.png)

Chart Type: network_diagram | Title: Technical Review Report | Page 3 | Categories: J1, J2, J3, J4, J5, J6, J7 | Nodes: J1, J2, J3, J4, J5, J6, J7 | Relationships: J1 is connected to J2 and J5; J2 is connected to J1, J5, J3, and J6; J3 is connected to J2, J4, and J6; J4 is connected to J3 and J7; J5 is connected to J1 and J2; J6 is connected to J2, J3, and J7; J7 is connected to J4 and J6 | Confidence: 0.975

Other

| Source   | Relationship   | Target   |
|----------|----------------|----------|
| J1       | connected_to   | J2       |
| J1       | connected_to   | J5       |
| J2       | connected_to   | J5       |
| J2       | connected_to   | J3       |
| J2       | connected_to   | J6       |
| J3       | connected_to   | J4       |
| J3       | connected_to   | J6       |
| J4       | connected_to   | J7       |
| J6       | connected_to   | J7       |

{'is_chart': False, 'is_diagram': True, 'is_general_image': False, 'chart_type': 'network_diagram', 'title': 'Technical Review Report | Page 3', 'description': 'A network diagram consisting of 7 nodes labeled J1 through J7 connected by undirected lines.', 'x_axis_label': '', 'y_axis_label': '', 'legends': [], 'categories': ['J1', 'J2', 'J3', 'J4', 'J5', 'J6', 'J7'], 'confidence': '0.975', 'extraction_sources': ['rapidocr', 'opencv', 'gemini_vlm'], 'panels': [], 'diagram_type': 'network_diagram', 'extracted_text': ['J2', 'J4', 'Q', 'J3', ')J7', 'J5', 'J6', 'J1', 'J7'], 'shapes': [{'shape_type': 'circle', 'text': 'J1'}, {'shape_type': 'circle', 'text': 'J2'}, {'shape_type': 'circle', 'text': 'J3'}, {'shape_type': 'circle', 'text': 'J4'}, {'shape_type': 'circle', 'text': 'J5'}, {'shape_type': 'circle', 'text': 'J6'}, {'shape_type': 'circle', 'text': 'J7'}], 'nodes': [{'node_id': 'N1', 'node_text': 'J1', 'node_shape': 'circle', 'confidence': 0.95}, {'node_id': 'N2', 'node_text': 'J2', 'node_shape': 'circle', 'confidence': 0.95}, {'node_id': 'N3', 'node_text': 'J3', 'node_shape': 'circle', 'confidence': 0.95}, {'node_id': 'N4', 'node_text': 'J4', 'node_shape': 'circle', 'confidence': 0.95}, {'node_id': 'N5', 'node_text': 'J5', 'node_shape': 'circle', 'confidence': 0.95}, {'node_id': 'N6', 'node_text': 'J6', 'node_shape': 'circle', 'confidence': 0.95}, {'node_id': 'N7', 'node_text': 'J7', 'node_shape': 'circle', 'confidence': 0.95}], 'connections': [{'source_id': 'N1', 'source_text': 'J1', 'target_id': 'N2', 'target_text': 'J2', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N1', 'source_text': 'J1', 'target_id': 'N5', 'target_text': 'J5', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N2', 'source_text': 'J2', 'target_id': 'N5', 'target_text': 'J5', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N2', 'source_text': 'J2', 'target_id': 'N3', 'target_text': 'J3', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N2', 'source_text': 'J2', 'target_id': 'N6', 'target_text': 'J6', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N3', 'source_text': 'J3', 'target_id': 'N4', 'target_text': 'J4', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N3', 'source_text': 'J3', 'target_id': 'N6', 'target_text': 'J6', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N4', 'source_text': 'J4', 'target_id': 'N7', 'target_text': 'J7', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}, {'source_id': 'N6', 'source_text': 'J6', 'target_id': 'N7', 'target_text': 'J7', 'directed': False, 'relation': 'connected_to', 'connector_type': 'line', 'confidence': 0.95}], 'relationships': ['J1 is connected to J2 and J5', 'J2 is connected to J1, J5, J3, and J6', 'J3 is connected to J2, J4, and J6', 'J4 is connected to J3 and J7', 'J5 is connected to J1 and J2', 'J6 is connected to J2, J3, and J7', 'J7 is connected to J4 and J6'], 'labels_detected': ['J2', 'J4', 'Q', 'J3', ')J7', 'J5', 'J6', 'J1', 'J7']}

Figure 3. Nodes and links are schematic; not to scale.