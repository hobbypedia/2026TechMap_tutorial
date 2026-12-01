import Foundation

/// Fetches environmental data for the given coordinates from Open-Meteo's free Weather and Air Quality REST APIs.
/// Open-Meteo의 무료 Weather/Air Quality REST API에서 지정 좌표의 환경 데이터를 가져옵니다.
final class OpenMeteoAirQualityService: AirQualityServiceProtocol, @unchecked Sendable {
    private let session: URLSession
    private let decoder: JSONDecoder

    init(session: URLSession = .shared, decoder: JSONDecoder = JSONDecoder()) {
        self.session = session
        self.decoder = decoder
    }

    /// Requests current temperature, surface wind, PM2.5, and UV Index concurrently for the given coordinates.
    /// 지정한 좌표의 현재 기온, 지상 바람, PM2.5와 UV Index를 병렬로 요청합니다.
    /// - Parameters:
    ///   - latitude: The latitude to query.
    ///     조회할 위도입니다.
    ///   - longitude: The longitude to query.
    ///     조회할 경도입니다.
    /// - Returns: A snapshot containing environmental readings and their timestamp; the location service supplies the location name.
    ///   환경 수치와 측정 시각을 포함한 스냅샷입니다. 지역 이름은 위치 서비스 계층에서 보완합니다.
    /// - Throws: Throws distinct errors for URL construction, HTTP status, response validation, decoding, networking, and cancellation.
    ///   URL, HTTP, 응답, 디코딩, 네트워크 및 취소 오류를 구분해 던집니다.
    func fetchCurrentAirQuality(
        latitude: Double,
        longitude: Double
    ) async throws -> AirQualitySnapshot {
        do {
            let coordinateItems = [
                URLQueryItem(name: "latitude", value: String(format: "%.4f", latitude)),
                URLQueryItem(name: "longitude", value: String(format: "%.4f", longitude)),
                URLQueryItem(name: "timezone", value: "auto")
            ]
            let airURL = try makeURL(
                base: "https://air-quality-api.open-meteo.com/v1/air-quality",
                queryItems: coordinateItems + [URLQueryItem(name: "current", value: "pm2_5,uv_index")]
            )
            let weatherURL = try makeURL(
                base: "https://api.open-meteo.com/v1/forecast",
                queryItems: coordinateItems + [
                    URLQueryItem(
                        name: "current",
                        value: "temperature_2m,wind_speed_10m,wind_direction_10m"
                    ),
                    URLQueryItem(name: "daily", value: "sunrise,sunset"),
                    URLQueryItem(name: "forecast_days", value: "1"),
                    URLQueryItem(name: "wind_speed_unit", value: "ms")
                ]
            )

            // Start both independent requests before awaiting them, then merge their results.
            // 서로 독립적인 두 요청을 먼저 시작한 뒤 함께 기다리고 결과를 합칩니다.
            async let airResponse: AirQualityAPIResponse = fetch(AirQualityAPIResponse.self, from: airURL)
            async let weatherResponse: WeatherForecastAPIResponse = fetch(WeatherForecastAPIResponse.self, from: weatherURL)
            let (air, weather) = try await (airResponse, weatherResponse)
            let (sunrise, sunset) = try makeSunTimes(from: weather)

            return AirQualitySnapshot(
                locationName: "현재 위치",
                measuredAt: air.current.time,
                temperature: weather.current.temperature,
                pm25: air.current.pm25,
                uvIndex: air.current.uvIndex,
                windSpeed: weather.current.windSpeed,
                windDirection: weather.current.windDirection,
                sunrise: sunrise,
                sunset: sunset
            )
        } catch is CancellationError {
            throw AirQualityServiceError.cancelled
        } catch let error as URLError where error.code == .cancelled {
            throw AirQualityServiceError.cancelled
        } catch let error as AirQualityServiceError {
            throw error
        } catch {
            throw AirQualityServiceError.networkFailed
        }
    }

    /// Converts local ISO 8601 strings returned with timezone=auto into absolute dates.
    /// timezone=auto로 받은 현지 ISO 8601 문자열을 절대 시각으로 변환합니다.
    private func makeSunTimes(from response: WeatherForecastAPIResponse) throws -> (Date, Date) {
        guard let sunriseText = response.daily.sunrise.first,
              let sunsetText = response.daily.sunset.first else {
            throw AirQualityServiceError.decodingFailed
        }

        let formatter = DateFormatter()
        formatter.locale = Locale(identifier: "en_US_POSIX")
        formatter.calendar = Calendar(identifier: .gregorian)
        formatter.dateFormat = "yyyy-MM-dd'T'HH:mm"
        // Interpret local sunrise and sunset in the response time zone, not the device time zone.
        // 현지 일출, 일몰을 기기 시간대가 아닌 응답에 포함된 시간대로 해석합니다.
        formatter.timeZone = TimeZone(identifier: response.timezone)
            ?? TimeZone(secondsFromGMT: response.utcOffsetSeconds)

        guard let sunrise = formatter.date(from: sunriseText),
              let sunset = formatter.date(from: sunsetText),
              sunrise < sunset else {
            throw AirQualityServiceError.decodingFailed
        }
        return (sunrise, sunset)
    }

    /// Builds an encoded request URL from a base endpoint and query items.
    /// 기본 엔드포인트와 쿼리 항목으로 인코딩된 요청 URL을 구성합니다.
    private func makeURL(base: String, queryItems: [URLQueryItem]) throws -> URL {
        guard var components = URLComponents(string: base) else {
            throw AirQualityServiceError.invalidURL
        }
        components.queryItems = queryItems
        guard let url = components.url else {
            throw AirQualityServiceError.invalidURL
        }
        return url
    }

    /// Checks the HTTP response before decoding JSON into the requested response type.
    /// JSON을 요청한 응답 타입으로 디코딩하기 전에 HTTP 응답을 검사합니다.
    private func fetch<Response: Decodable>(
        _ type: Response.Type,
        from url: URL
    ) async throws -> Response {
        let (data, response) = try await session.data(from: url)
        guard let httpResponse = response as? HTTPURLResponse else {
            throw AirQualityServiceError.invalidResponse
        }
        guard (200...299).contains(httpResponse.statusCode) else {
            throw AirQualityServiceError.httpError(httpResponse.statusCode)
        }
        do {
            return try decoder.decode(type, from: data)
        } catch {
            throw AirQualityServiceError.decodingFailed
        }
    }
}
