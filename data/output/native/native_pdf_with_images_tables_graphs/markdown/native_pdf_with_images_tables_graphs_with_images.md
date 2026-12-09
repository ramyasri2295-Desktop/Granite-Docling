## Bengaluru Urban Mobility: A Sample Data Report

Native PDF sample containing selectable text, embedded images, tables, charts and a process diagram

## 1. Executive Summary

This report presents a fictional sample of urban mobility indicators for document-processing tests. It combines digitally generated text with embedded visual elements and structured tables. The figures are illustrative and should not be treated as official Bengaluru transport statistics.

## 2. Mobility Network Overview

An integrated journey may connect a residential neighbourhood to a feeder bus, then to a metro station, and finally to a workplace or another destination. Clear interchange information and safe pedestrian access can make these transfers easier.

![Image](file:///P:/Granite%20Docling%20v2/data/output/native/native_pdf_with_images_tables_graphs/images/image_000000_3d0ed1c09b2e6a53d3c29ae76e8c0751852a8ce855df612af22557d3ee82d7ca.png)

Chart Type: flow_chart | Categories: Residential areas, Feeder bus, Metro station, Workplace / destination | Nodes: Residential areas, Feeder bus, Metro station, Workplace / destination | Relationships: Residential areas leads to Feeder bus; Feeder bus leads to Metro station; Metro station leads to Workplace / destination | Confidence: 0.988

Flow chart

| Source            | Relationship   | Target                  |
|-------------------|----------------|-------------------------|
| Residential areas | leads_to       | Feeder bus              |
| Feeder bus        | leads_to       | Metro station           |
| Metro station     | leads_to       | Workplace / destination |

{'is_chart': False, 'is_diagram': True, 'is_general_image': False, 'chart_type': 'flow_chart', 'title': '', 'description': 'A simple linear flow chart showing the stages of commuting from residential areas to the workplace via feeder bus and metro station.', 'x_axis_label': '', 'y_axis_label': '', 'legends': [], 'categories': ['Residential areas', 'Feeder bus', 'Metro station', 'Workplace / destination'], 'confidence': '0.988', 'extraction_sources': ['rapidocr', 'opencv', 'gemini_vlm'], 'panels': [], 'diagram_type': 'flow_chart', 'extracted_text': ['Residential areas', 'Feeder bus', 'Metro station', 'Workplace / destination', 'Residential', 'Feeder', 'Metro', 'Workplace /', 'areas', 'bus', 'station', 'destination'], 'shapes': [{'shape_type': 'box', 'text': 'Residential areas'}, {'shape_type': 'box', 'text': 'Feeder bus'}, {'shape_type': 'box', 'text': 'Metro station'}, {'shape_type': 'box', 'text': 'Workplace / destination'}], 'nodes': [{'node_id': 'N1', 'node_text': 'Residential areas', 'node_shape': 'box', 'confidence': 0.99}, {'node_id': 'N2', 'node_text': 'Feeder bus', 'node_shape': 'box', 'confidence': 0.99}, {'node_id': 'N3', 'node_text': 'Metro station', 'node_shape': 'box', 'confidence': 0.99}, {'node_id': 'N4', 'node_text': 'Workplace / destination', 'node_shape': 'box', 'confidence': 0.99}], 'connections': [{'source_id': 'N1', 'source_text': 'Residential areas', 'target_id': 'N2', 'target_text': 'Feeder bus', 'directed': True, 'relation': 'leads_to', 'connector_type': 'arrow', 'confidence': 0.99}, {'source_id': 'N2', 'source_text': 'Feeder bus', 'target_id': 'N3', 'target_text': 'Metro station', 'directed': True, 'relation': 'leads_to', 'connector_type': 'arrow', 'confidence': 0.99}, {'source_id': 'N3', 'source_text': 'Metro station', 'target_id': 'N4', 'target_text': 'Workplace / destination', 'directed': True, 'relation': 'leads_to', 'connector_type': 'arrow', 'confidence': 0.99}], 'relationships': ['Residential areas leads to Feeder bus', 'Feeder bus leads to Metro station', 'Metro station leads to Workplace / destination'], 'labels_detected': ['Residential areas', 'Feeder bus', 'Metro station', 'Workplace / destination', 'Residential', 'Feeder', 'Metro', 'Workplace /', 'areas', 'bus', 'station', 'destination']}

Figure 1. Illustrative first- and last-mile public transport connection.

## 3. Sample Monthly Ridership

The sample data below shows an upward trend over six months. The bar chart is embedded as an image, while the underlying values are also provided in a table for comparison.

![Image](file:///P:/Granite%20Docling%20v2/data/output/native/native_pdf_with_images_tables_graphs/images/image_000001_c095c72e68ce034499149326059b475c4d364ecf544fda897468558b16e08ded.png)

Chart Type: bar_chart | Title: Monthly Public Transport Ridership | X-Axis: Month | Y-Axis: Ridership (thousand passengers) | Legends: Series 1 | Categories: Jan, Feb, Mar, Apr, May, Jun | Confidence: 0.956

Bar chart

| Month   |   Series 1 |
|---------|------------|
| Jan     |      42.12 |
| Feb     |      48.18 |
| Mar     |      51.21 |
| Apr     |      58.18 |
| May     |      63.03 |
| Jun     |      71.21 |

{'is_chart': True, 'is_diagram': False, 'is_general_image': False, 'chart_type': 'bar_chart', 'title': 'Monthly Public Transport Ridership', 'description': 'A bar chart showing monthly public transport ridership in thousands of passengers from January to June.', 'x_axis_label': 'Month', 'y_axis_label': 'Ridership (thousand passengers)', 'legends': ['Series 1'], 'categories': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'], 'confidence': '0.956', 'extraction_sources': ['rapidocr', 'opencv', 'gemini_vlm'], 'panels': [{'chart_type': 'bar_chart', 'title': 'Monthly Public Transport Ridership', 'x_axis_label': 'Month', 'y_axis_label': 'Ridership (thousand passengers)', 'legends': ['Series 1'], 'categories': ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun'], 'data_series': [{'series_name': 'Series 1', 'points': [{'point_label': 'Jun', 'point_value': '71.212', 'percentage': '21.3'}, {'point_label': 'May', 'point_value': '63.03', 'percentage': '18.9'}, {'point_label': 'Apr', 'point_value': '58.182', 'percentage': '17.4'}, {'point_label': 'Mar', 'point_value': '51.212', 'percentage': '15.3'}, {'point_label': 'Feb', 'point_value': '48.182', 'percentage': '14.4'}, {'point_label': 'Jan', 'point_value': '42.121', 'percentage': '12.6'}]}]}], 'extracted_text': ['Monthly Public Transport Ridership', 'Ridership (thousand passengers)', '60', '40', '20', '0', 'Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Month']}

Figure 2. Monthly public transport ridership (illustrative).

| Month    |   Ridership (thousand passengers) | Change from previous month   |
|----------|-----------------------------------|------------------------------|
| January  |                                42 | —                            |
| February |                                48 | +14.3%                       |
| March    |                                51 | +6.3%                        |
| April    |                                58 | +13.7%                       |

| Month   |   Ridership (thousand passengers) | Change from previous month   |
|---------|-----------------------------------|------------------------------|
| May     |                                63 | +8.6%                        |
| June    |                                71 | +12.7%                       |

## 4. Estimated Travel Mode Share

The pie chart illustrates a hypothetical distribution of daily travel modes. Bus and metro together account for 70% of the sample distribution.

Estimated Mode Share

![Image](file:///P:/Granite%20Docling%20v2/data/output/native/native_pdf_with_images_tables_graphs/images/image_000002_fb1e1484d128a9e0cf73c8a08784b2bc4881e4d246bd216a8ff2a4776f907cf8.png)

Chart Type: pie_chart | Title: Estimated Mode Share | Legends: Bus, Walking/Cycling, Private vehicle, Metro | Categories: Bus, Walking/Cycling, Private vehicle, Metro | Confidence: 0.955

Pie chart

| Category        |   Value | Percentage (%)   |
|-----------------|---------|------------------|
| Bus             |      38 | 38.0%            |
| Walking/Cycling |       8 | 8.0%             |
| Private vehicle |      22 | 22.0%            |
| Metro           |      32 | 32.0%            |

{'is_chart': True, 'is_diagram': False, 'is_general_image': False, 'chart_type': 'pie_chart', 'title': 'Estimated Mode Share', 'description': 'A pie chart showing the estimated mode share percentages for Bus, Metro, Private vehicle, and Walking/Cycling.', 'x_axis_label': '', 'y_axis_label': '', 'legends': ['Bus', 'Walking/Cycling', 'Private vehicle', 'Metro'], 'categories': ['Bus', 'Walking/Cycling', 'Private vehicle', 'Metro'], 'confidence': '0.955', 'extraction_sources': ['rapidocr', 'opencv', 'gemini_vlm'], 'panels': [{'chart_type': 'pie_chart', 'title': 'Estimated Mode Share', 'x_axis_label': '', 'y_axis_label': '', 'legends': ['Bus', 'Walking/Cycling', 'Private vehicle', 'Metro'], 'categories': ['Bus', 'Walking/Cycling', 'Private vehicle', 'Metro'], 'data_series': [{'series_name': 'slices', 'points': [{'point_label': 'Bus', 'point_value': '38.0', 'percentage': '38.0', 'share_pct_est': '37.5'}, {'point_label': 'Walking/Cycling', 'point_value': '8.0', 'percentage': '8.0', 'share_pct_est': '7.5'}, {'point_label': 'Private vehicle', 'point_value': '22.0', 'percentage': '22.0', 'share_pct_est': '21.5'}, {'point_label': 'Metro', 'point_value': '32.0', 'percentage': '32.0', 'share_pct_est': '31.8'}]}]}], 'extracted_text': ['Walking/Cycling', '8%', 'Bus', 'Private vehicle', '38%', '22%', '32%', 'Metro']}

Figure 3. Estimated travel mode share (illustrative).

## 5. Supporting Observations

| Area                  | Observation                                           | Potential action                                 |
|-----------------------|-------------------------------------------------------|--------------------------------------------------|
| Bus access            | Some neighbourhoods may be far from frequent route    | Receive feedback feeder routes and stop spacing. |
| Metro interchange     | Transfers can add time when walking links are unclean | Improve signs and pedestrian connections.        |
| Street environment    | Unsafe crossings can discourage walking.              | Provide accessible crossings and footpaths.      |
| Passenger information | Unclear arrival information makes planning difficult. | Publish consistent real-time updates.            |

## 6. Conclusion

A useful urban mobility assessment combines numerical indicators with maps or diagrams, explanatory text, and clearly structured tables. This sample is designed to test extraction of paragraphs, headings, tables, embedded figures, captions, and reading order in a native PDF workflow.

Note: All data and findings in this sample report are fictional and provided only for testing.