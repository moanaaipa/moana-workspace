class CustomStatusError(Exception):
    
    message_format = "Something went wrong. Please try again later."
    
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def get_message(self):
        if not self.message:
            return self.message_format
        return self.message


class VideoTooLongError(CustomStatusError):
    
    message_format = "Video is too long. Please upload a video that is less than {max_lenght} minutes long."
    
    def __init__(self, max_lenght, *args, **kwargs):
        self.message = self.message_format.format(max_lenght=max_lenght)
        super().__init__(*args, **kwargs)
    
class InvalidYoutubeUrlError(CustomStatusError):
    
    message_format = "Unable to process the provided URL ({url}). Please check the URL and try again."
    
    def __init__(self, url, *args, **kwargs):
        self.message = self.message_format.format(url=url)
        super().__init__(*args, **kwargs)