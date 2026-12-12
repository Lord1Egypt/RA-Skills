# StayAPI identifiers and resolvers

Resolve once, preserve the exact returned identifier, then use it on the provider's
next call. IDs are provider-specific; a search card is not a confirmed booking.

| You have | Resolve with | Reuse as |
|---|---|---|
| Booking city/area | `booking_lookup_destination` with the bare city name | Signed `dest_id` for `booking_search_hotels`; adding a region can bias results toward HOTEL matches. |
| Booking hotel URL | `GET /v1/booking/hotel/url-to-id`, or pass URL to supported detail/review/room tools | Numeric `hotel_id`; slow, 5–40 seconds. |
| Airbnb destination | `airbnb_search_listings(location=...)` | Listing cards, `page` 1–15 (18 each); `location` may be a postal code; no property-name lookup. |
| Airbnb URL | Pass URL directly | `listing_id`; local parse. |
| Expedia destination/name | `expedia_lookup_destination`, then `expedia_hotel_lookup` | `region_id`, then numeric `property_id` for details/rates/reviews. |
| Vrbo destination | `vrbo_lookup_destination`, then dated `vrbo_search_listings` | Internal `property_id` for reviews and `expedia_hotel_rates` pricing; distinct public `listing_id` for URLs only. |
| Vrbo listing URL | `vrbo_listing_url_to_id` | Internal `property_id`; reads the listing page (up to ~30 s), so cache it. |
| Ctrip city/place | `ctrip_lookup_destination` | `city_id` for `ctrip_search_hotels`; ambiguous or region matches return `suggestions` to choose from. |
| Google Travel hotel name | `google_travel_resolve` or `google_travel_search` | Opaque `entity_token` for the other Google Travel tools. |
| Google Maps place | `google_maps_search` or `google_reviews_for_place(query=...)` | Returned `data_id` for `google_maps_place` details and review pagination. |
| Place coordinates | `meta_coordinates_lookup` | Latitude/longitude for OpenTable, Accor, IHG and Wyndham. |
| TripAdvisor place/URL | `tripadvisor_geo_search` or pass URL | `geo_id` / `location_id`. |
| Agoda hotel name | `agoda_hotel_lookup` | Select a candidate numeric `hotel_id`; suggestions are not dated availability. |
| Agoda city ID and stay | `agoda_search_hotels` | Hotel IDs from dated ranked cards; preserve source prices and pagination counts. |
| Accor, Agoda, Ctrip, IHG, Wyndham, Radisson, OpenTable, WeHotel URL | Provider `*_url_to_id` tool | Provider-specific ID. |
| HolidayCheck hotel name/URL | `holidaycheck_hotels_search` / `holidaycheck_hotel_url_to_id` | Lowercase UUID. |
| Marriott property | `marriott_bonvoy_search` by coordinates | `property_id` for rooms. |
| IHG / Wyndham property | `ihg_search` / `wyndham_search` by coordinates | IHG `hotel_code` / Wyndham `property_id` for rooms. |
| Hilton URL/place | `hilton_hotel_url_to_id` or `hilton_search` | Seven-character `hotel_code`. |
| Hyatt hotel URL | `hyatt_hotel_url_to_id` | Lowercase five-character `hotel_code` for `hyatt_hotel_rooms`; extraction does not verify property existence. |
