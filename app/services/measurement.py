
import geopandas as gpd


POLYGON_TYPES = {"Polygon", "MultiPolygon"}
LINE_TYPES = {"LineString", "MultiLineString"}
POINT_TYPES = {"Point", "MultiPoint"}


def calculate_measurements(features, source_crs):
    """
    Calculate area and length after transforming geometries
    into an appropriate projected coordinate system.
    """

    results = []

    if not features:
        return {
            "measurement_crs": None,
            "measurements": []
        }

    # CRS is essential for reliable metric measurements.
    if not source_crs:
        for index, feature in enumerate(features):
            geometry = feature.get("geometry")
            geometry_type = (
                geometry.get("type", "Unknown")
                if geometry else "Unknown"
            )

            results.append({
                "feature_index": index,
                "geometry_type": geometry_type,
                "measurement_status": "UNAVAILABLE",
                "reason": "Source CRS is missing."
            })

        return {
            "measurement_crs": None,
            "measurements": results
        }

    # Build a GeoDataFrame using the original source CRS.
    gdf = gpd.GeoDataFrame.from_features(
        features,
        crs=source_crs
    )

    # Convert to geographic coordinates.
    geographic_gdf = gdf.to_crs("EPSG:4326")

    # Identify geometries that can be used for CRS estimation.
    valid_indices = [
        index
        for index, geometry in enumerate(geographic_gdf.geometry)
        if geometry is not None and not geometry.is_empty
    ]

    # Handle files containing only missing or empty geometries.
    if not valid_indices:
        for index, geometry in enumerate(gdf.geometry):
            results.append({
                "feature_index": index,
                "geometry_type": (
                    geometry.geom_type
                    if geometry is not None
                    else "Unknown"
                ),
                "measurement_status": "UNSUPPORTED",
                "reason": "Geometry is missing or empty."
            })

        return {
            "measurement_crs": None,
            "measurements": results
        }

    # Estimate UTM using only non-empty geometries.
    valid_gdf = geographic_gdf.iloc[valid_indices]

    projected_crs = valid_gdf.estimate_utm_crs()

    if projected_crs is None:
        raise ValueError(
            "Unable to determine a suitable projected CRS."
        )

    # Transform only usable geometries.
    projected_gdf = valid_gdf.to_crs(projected_crs)

    # Map projected geometries back to original feature indexes.
    projected_geometries = {
        original_index: geometry
        for original_index, geometry in zip(
            valid_indices,
            projected_gdf.geometry
        )
    }

    # Calculate measurements for each original feature.
    for index, original in enumerate(gdf.geometry):

        if original is None or original.is_empty:
            results.append({
                "feature_index": index,
                "geometry_type": (
                    original.geom_type
                    if original is not None
                    else "Unknown"
                ),
                "measurement_status": "UNSUPPORTED",
                "reason": "Geometry is missing or empty."
            })
            continue

        geometry_type = original.geom_type
        projected = projected_geometries[index]

        result = {
            "feature_index": index,
            "geometry_type": geometry_type,
            "measurement_status": "COMPLETED"
        }

        if geometry_type in POLYGON_TYPES:

            result["measurement_type"] = "area"
            result["area_sqm"] = round(projected.area, 3)

        elif geometry_type in LINE_TYPES:

            result["measurement_type"] = "length"
            result["length_m"] = round(projected.length, 3)

        elif geometry_type in POINT_TYPES:

            result["measurement_type"] = "none"
            result["measurement_status"] = "NOT_REQUIRED"

        else:

            result["measurement_status"] = "UNSUPPORTED"
            result["reason"] = (
                f"Measurement not supported for {geometry_type}."
            )

        results.append(result)

    return {
        "measurement_crs": str(projected_crs),
        "measurements": results
    }
